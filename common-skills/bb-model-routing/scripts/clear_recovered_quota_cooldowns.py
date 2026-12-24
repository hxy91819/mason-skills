#!/usr/bin/env python3
"""Clear quota-window cooldowns once live usage shows the account has quota again.

Route weights are never changed. Prints nothing when there is nothing to clear.
A provider counts as recovered when usage status is ok and every reported window
is strictly under 98% used. Missing or unreadable usage is left cooled.

A provider that still carries route weight but whose account has expired or lost
its authentication cannot recover by waiting, so it is printed as
"needs re-auth: <provider> (<status>)" at most once per AUTH_ALERT_INTERVAL_SECONDS.
"""

import argparse
import fcntl
import json
import subprocess
import sys
import time
from pathlib import Path

import yaml

LEDGER_PATH = Path.home() / ".cache/bb-dispatch/ledger.json"
CONFIG_PATH = Path.home() / ".config/bb-dispatch/config.yaml"
AUTH_STATE_PATH = Path.home() / ".cache/bb-dispatch/auth-alerts.json"
RECOVERED_USED_PERCENT = 98.0
QUOTA_REASONS = {"quota window", "额度窗口"}
# Repeating a re-auth reminder more often than this turns a rare signal into noise.
AUTH_ALERT_INTERVAL_SECONDS = 12 * 3600
AUTH_BROKEN_STATUSES = {"expired", "unauthenticated"}
# A cooldown pinned to a long subscription window should not outlive a day unseen: the account may have recovered
# without a readable usage window, and only a real dispatch can prove otherwise.
STALE_COOLDOWN_SECONDS = 24 * 3600


def get_usage():
    res = subprocess.run(["bb", "settings", "usage", "--json"], capture_output=True, text=True, timeout=30)
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip() or "bb settings usage failed")
    data = json.loads(res.stdout)
    if not isinstance(data, dict):
        raise RuntimeError("usage payload is not an object")
    return data


def usage_recovered(info):
    if not isinstance(info, dict) or info.get("status") != "ok":
        return False
    windows = info.get("windows") or []
    if not isinstance(windows, list) or not windows:
        return False
    percents = []
    for window in windows:
        if not isinstance(window, dict) or window.get("usedPercent") is None:
            return False
        percents.append(float(window["usedPercent"]))
    return max(percents) < RECOVERED_USED_PERCENT


def quota_targets(ledger, now):
    """Providers that still have a quota cooldown or a future quota reset."""
    now = int(now)
    providers = set()
    for cd in (ledger.get("cooldowns") or {}).values():
        if not isinstance(cd, dict) or int(cd.get("until") or 0) <= now:
            continue
        if cd.get("quota") is True or cd.get("reason") in QUOTA_REASONS:
            if cd.get("provider"):
                providers.add(cd["provider"])
    for entry in ledger.get("entries") or []:
        if not isinstance(entry, dict):
            continue
        if entry.get("quota") is True and int(entry.get("quota_reset_ts") or 0) > now and entry.get("provider"):
            providers.add(entry["provider"])
    return providers


def release_recovered(ledger, usage, now):
    """Drop recovered quota cooldowns. Returns cleared provider|model keys."""
    now = int(now)
    recovered = {provider for provider in quota_targets(ledger, now) if usage_recovered(usage.get(provider))}
    cleared = []
    cooldowns = ledger.setdefault("cooldowns", {})
    for key, cd in list(cooldowns.items()):
        if not isinstance(cd, dict) or cd.get("provider") not in recovered:
            continue
        if int(cd.get("until") or 0) <= now:
            continue
        if cd.get("quota") is True or cd.get("reason") in QUOTA_REASONS:
            cooldowns.pop(key, None)
            cleared.append(key)
    for entry in ledger.get("entries") or []:
        if not isinstance(entry, dict) or entry.get("provider") not in recovered:
            continue
        if int(entry.get("quota_reset_ts") or 0) <= now:
            continue
        entry.pop("quota_reset_ts", None)
        if entry.get("handoff_request"):
            entry["quota_recovered"] = True
        key = f"{entry.get('provider')}|{entry.get('model')}"
        if key not in cleared:
            cleared.append(key)
    return cleared


def weighted_providers(config_path):
    """Providers behind candidate routes that still carry weight and so should be dispatchable."""
    try:
        config = yaml.safe_load(Path(config_path).read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return set()
    if not isinstance(config, dict):
        return set()
    agents = config.get("agents") if isinstance(config.get("agents"), dict) else {}
    providers = set()
    for route in (config.get("defaults") or {}).values():
        if not isinstance(route, dict):
            continue
        candidates = route.get("candidates")
        if isinstance(candidates, dict):
            pairs = candidates.items()
        elif isinstance(candidates, list):
            pairs = [(alias, 1) for alias in candidates]
        else:
            continue
        for alias, weight in pairs:
            if not isinstance(weight, (int, float)) or weight <= 0:
                continue
            agent = agents.get(alias) if isinstance(agents.get(alias), dict) else {}
            providers.add(str(agent.get("provider") or alias))
    return providers


def load_state(state_path):
    try:
        state = json.loads(Path(state_path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return state if isinstance(state, dict) else {}


def save_state(state_path, state):
    state_path = Path(state_path)
    state_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = state_path.with_suffix(state_path.suffix + ".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(state_path)


def record_alert(state, key, status, now, interval):
    """True when this status is new or the last report is older than interval."""
    previous = state.get(key) if isinstance(state.get(key), dict) else {}
    if previous.get("status") == status and now - int(previous.get("alerted_at") or 0) < interval:
        return False
    state[key] = {"status": status, "alerted_at": int(now)}
    return True


def auth_alerts(usage, providers, now, state_path, interval=AUTH_ALERT_INTERVAL_SECONDS, dry_run=False):
    """Weighted providers whose account needs attention before it can dispatch again."""
    state = load_state(state_path)
    alerts = []
    for provider in sorted(providers):
        info = usage.get(provider) if isinstance(usage, dict) else None
        if not isinstance(info, dict):
            continue
        status = str(info.get("status") or "")
        if status not in AUTH_BROKEN_STATUSES:
            continue
        if record_alert(state, provider, status, now, interval):
            alerts.append((provider, status))
    if alerts and not dry_run:
        save_state(state_path, state)
    return alerts


def stale_alerts(ledger, usage, now, state_path, cleared=(), min_age=STALE_COOLDOWN_SECONDS,
                 interval=AUTH_ALERT_INTERVAL_SECONDS, dry_run=False):
    """Quota cooldowns that outlived min_age while live usage still cannot confirm the account recovered."""
    state = load_state(state_path)
    alerts = []
    for key, cd in sorted((ledger.get("cooldowns") or {}).items()):
        if not isinstance(cd, dict) or key in cleared or int(cd.get("until") or 0) <= now:
            continue
        if not (cd.get("quota") is True or cd.get("reason") in QUOTA_REASONS):
            continue
        age = now - int(cd.get("since") or now)
        if age < min_age:
            continue
        info = usage.get(cd.get("provider")) if isinstance(usage, dict) else None
        status = str(info.get("status")) if isinstance(info, dict) else "unreadable"
        if record_alert(state, key, f"stale:{status}", now, interval):
            alerts.append((key, status, age // 3600))
    if alerts and not dry_run:
        save_state(state_path, state)
    return alerts


def load_ledger(path):
    if not path.exists():
        return {"version": 1, "entries": [], "rollups": {}, "cooldowns": {}}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise RuntimeError(f"invalid ledger {path}")
    data.setdefault("cooldowns", {})
    data.setdefault("entries", [])
    return data


def save_ledger(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def run(ledger_path, usage, now=None, dry_run=False):
    now = int(time.time() if now is None else now)
    if not ledger_path.exists():
        return []
    lock_path = ledger_path.with_name(ledger_path.name + ".lock")
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with open(lock_path, "a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        ledger = load_ledger(ledger_path)
        if not quota_targets(ledger, now):
            return []
        cleared = release_recovered(ledger, usage, now)
        if cleared and not dry_run:
            save_ledger(ledger_path, ledger)
        return cleared


def main(argv=None):
    parser = argparse.ArgumentParser(description="Clear quota cooldowns after usage shows the account recovered")
    parser.add_argument("--ledger", default=str(LEDGER_PATH))
    parser.add_argument("--config", default=str(CONFIG_PATH))
    parser.add_argument("--auth-state", default=str(AUTH_STATE_PATH))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    path = Path(args.ledger)
    now = int(time.time())
    try:
        usage = get_usage()
    except (OSError, subprocess.TimeoutExpired, json.JSONDecodeError, RuntimeError) as exc:
        print(f"quota recovery check failed: {exc}", file=sys.stderr)
        return 1
    cleared = run(path, usage, now=now, dry_run=args.dry_run)
    if cleared:
        print("cleared quota cooldown: " + ", ".join(cleared))
    if path.exists():
        for key, status, hours in stale_alerts(load_ledger(path), usage, now, args.auth_state,
                                               cleared=cleared, dry_run=args.dry_run):
            print(f"stale quota cooldown: {key} for {hours}h (usage: {status})")
    for provider, status in auth_alerts(usage, weighted_providers(args.config), now, args.auth_state, dry_run=args.dry_run):
        print(f"needs re-auth: {provider} ({status})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
