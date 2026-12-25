import json
import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))
import clear_recovered_quota_cooldowns as job


def ledger_with(cooldown, entry=None):
    data = {"version": 1, "entries": [], "rollups": {}, "cooldowns": {}}
    if cooldown:
        data["cooldowns"]["codex|gpt-6.2-sol"] = cooldown
    if entry:
        data["entries"].append(entry)
    return data


class TestClearRecoveredQuota(unittest.TestCase):
    def test_low_usage_clears_quota_window_only(self):
        now = 1_000_000
        data = ledger_with({
            "provider": "codex", "model": "gpt-6.2-sol", "reason": "quota window",
            "since": now - 100, "until": now + 5000, "quota": True,
        })
        data["cooldowns"]["other|model"] = {
            "provider": "other", "model": "model", "reason": "spawn-failed",
            "since": now - 10, "until": now + 5000, "quota": False,
        }
        usage = {"codex": {"status": "ok", "windows": [{"usedPercent": 30}]}}
        cleared = job.release_recovered(data, usage, now)
        self.assertEqual(cleared, ["codex|gpt-6.2-sol"])
        self.assertNotIn("codex|gpt-6.2-sol", data["cooldowns"])
        self.assertIn("other|model", data["cooldowns"])

    def test_high_usage_keeps_cooldown(self):
        now = 1_000_000
        data = ledger_with({
            "provider": "codex", "model": "gpt-6.2-sol", "reason": "quota window",
            "until": now + 5000, "quota": True,
        })
        usage = {"codex": {"status": "ok", "windows": [{"usedPercent": 99}]}}
        self.assertEqual(job.release_recovered(data, usage, now), [])
        self.assertIn("codex|gpt-6.2-sol", data["cooldowns"])

    def test_unreadable_usage_keeps_cooldown(self):
        now = 1_000_000
        data = ledger_with({
            "provider": "codex-m", "model": "codex/gpt-6.2-sol", "reason": "quota window",
            "until": now + 5000, "quota": True,
        })
        data["cooldowns"]["codex-m|codex/gpt-6.2-sol"] = data["cooldowns"].pop("codex|gpt-6.2-sol")
        usage = {"codex-m": {"status": "unauthenticated"}}
        self.assertEqual(job.release_recovered(data, usage, now), [])

    def test_future_reset_is_dropped_when_recovered(self):
        now = 1_000_000
        data = ledger_with(None, {
            "provider": "codex-b", "model": "gpt-6.2-sol", "outcome": "failed",
            "quota": True, "quota_reset_ts": now + 8000,
        })
        usage = {"codex-b": {"status": "ok", "windows": [{"usedPercent": 12}, {"usedPercent": 40}]}}
        cleared = job.release_recovered(data, usage, now)
        self.assertEqual(cleared, ["codex-b|gpt-6.2-sol"])
        self.assertNotIn("quota_reset_ts", data["entries"][0])

    def test_run_writes_ledger_and_dry_run_does_not(self):
        now = 1_000_000
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "ledger.json"
            path.write_text(json.dumps(ledger_with({
                "provider": "codex", "model": "gpt-6.2-sol", "reason": "quota window",
                "until": now + 5000, "quota": True,
            })), encoding="utf-8")
            usage = {"codex": {"status": "ok", "windows": [{"usedPercent": 10}]}}
            cleared = job.run(path, usage, now=now, dry_run=True)
            self.assertEqual(cleared, ["codex|gpt-6.2-sol"])
            self.assertIn("codex|gpt-6.2-sol", json.loads(path.read_text())["cooldowns"])
            cleared = job.run(path, usage, now=now, dry_run=False)
            self.assertEqual(cleared, ["codex|gpt-6.2-sol"])
            self.assertNotIn("codex|gpt-6.2-sol", json.loads(path.read_text())["cooldowns"])


    def test_stale_quota_cooldown_alerts_after_a_day_and_then_throttles(self):
        now = 1_000_000
        data = ledger_with({
            "provider": "codex-b", "model": "gpt-6.3-astra", "reason": "quota window",
            "since": now - 30 * 3600, "until": now + 50 * 3600, "quota": True,
        })
        data["cooldowns"] = {"codex-b|gpt-6.3-astra": data["cooldowns"].pop("codex|gpt-6.2-sol")}
        with tempfile.TemporaryDirectory() as td:
            state = Path(td) / "auth-alerts.json"
            self.assertEqual(job.stale_alerts(data, {"codex-b": {"status": "ok"}}, now, state),
                             [("codex-b|gpt-6.3-astra", "ok", 30)])
            self.assertEqual(job.stale_alerts(data, {"codex-b": {"status": "ok"}}, now + 60, state), [])
            self.assertEqual(job.stale_alerts(data, {}, now, Path(td) / "other.json"),
                             [("codex-b|gpt-6.3-astra", "unreadable", 30)])

    def test_young_or_cleared_cooldown_is_not_stale(self):
        now = 1_000_000
        data = ledger_with({
            "provider": "codex-b", "model": "gpt-6.3-astra", "reason": "quota window",
            "since": now - 2 * 3600, "until": now + 50 * 3600, "quota": True,
        })
        data["cooldowns"] = {"codex-b|gpt-6.3-astra": data["cooldowns"].pop("codex|gpt-6.2-sol")}
        with tempfile.TemporaryDirectory() as td:
            state = Path(td) / "auth-alerts.json"
            self.assertEqual(job.stale_alerts(data, {"codex-b": {"status": "ok"}}, now, state), [])
            self.assertEqual(job.stale_alerts(data, {"codex-b": {"status": "ok"}}, now + 30 * 3600, state,
                                              cleared=["codex-b|gpt-6.3-astra"]), [])


class TestAuthAlerts(unittest.TestCase):
    def write_config(self, td, candidates, agents):
        path = Path(td) / "config.yaml"
        path.write_text(json.dumps({"defaults": candidates, "agents": agents}), encoding="utf-8")
        return path

    def test_weighted_providers_resolves_alias_and_skips_zero_weight(self):
        with tempfile.TemporaryDirectory() as td:
            path = self.write_config(td, {
                "medium": {"candidates": {"pi": 1, "codexl": 1, "cursor": 0}},
                "simple": {"candidates": ["agy"]},
            }, {"codexl": {"provider": "codex-l"}, "agy": {"provider": "acp-agy"}})
            self.assertEqual(job.weighted_providers(path), {"pi", "codex-l", "acp-agy"})

    def test_missing_config_yields_no_providers(self):
        self.assertEqual(job.weighted_providers(Path("/nonexistent/config.yaml")), set())

    def test_expired_weighted_provider_alerts_once_per_interval(self):
        now = 1_000_000
        with tempfile.TemporaryDirectory() as td:
            state = Path(td) / "auth-alerts.json"
            usage = {"codex-l": {"status": "expired"}, "codex-b": {"status": "ok"},
                     "claude-code": {"status": "error"}}
            providers = {"codex-l", "codex-b", "claude-code"}
            self.assertEqual(job.auth_alerts(usage, providers, now, state), [("codex-l", "expired")])
            self.assertEqual(job.auth_alerts(usage, providers, now + 60, state), [])
            self.assertEqual(job.auth_alerts(usage, providers, now + job.AUTH_ALERT_INTERVAL_SECONDS, state),
                             [("codex-l", "expired")])

    def test_status_change_alerts_again_and_dry_run_keeps_state(self):
        now = 1_000_000
        with tempfile.TemporaryDirectory() as td:
            state = Path(td) / "auth-alerts.json"
            self.assertEqual(job.auth_alerts({"codex-m": {"status": "unauthenticated"}},
                                             {"codex-m"}, now, state), [("codex-m", "unauthenticated")])
            self.assertTrue(state.exists())
            alerts = job.auth_alerts({"codex-m": {"status": "expired"}}, {"codex-m"}, now + 60, state, dry_run=True)
            self.assertEqual(alerts, [("codex-m", "expired")])
            self.assertEqual(json.loads(state.read_text())["codex-m"]["status"], "unauthenticated")


if __name__ == "__main__":
    unittest.main()
