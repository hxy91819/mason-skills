#!/usr/bin/env python3
"""Clear quota-window cooldowns once live usage shows the account has quota again.

Route weights are never changed. Prints nothing when there is nothing to clear.
A provider counts as recovered when usage status is ok and every reported window
is strictly under 98% used. Missing or unreadable usage is left cooled.
"""

import argparse
import fcntl
import json
import subprocess
import sys
import time
from pathlib import Path

LEDGER_PATH = Path.home() / ".cache/bb-dispatch/ledger.json"
RECOVERED_USED_PERCENT = 98.0
QUOTA_REASONS = {"quota window", "额度窗口"}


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
        key = f"{entry.get('provider')}|{entry.get('model')}"
        if key not in cleared:
            cleared.append(key)
    return cleared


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
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    path = Path(args.ledger)
    now = int(time.time())
    if path.exists():
        ledger = load_ledger(path)
        if not quota_targets(ledger, now):
            return 0
    try:
        usage = get_usage()
    except (OSError, subprocess.TimeoutExpired, json.JSONDecodeError, RuntimeError) as exc:
        print(f"quota recovery check failed: {exc}", file=sys.stderr)
        return 1
    cleared = run(path, usage, now=now, dry_run=args.dry_run)
    if cleared:
        print("cleared quota cooldown: " + ", ".join(cleared))
    return 0


if __name__ == "__main__":
    sys.exit(main())
