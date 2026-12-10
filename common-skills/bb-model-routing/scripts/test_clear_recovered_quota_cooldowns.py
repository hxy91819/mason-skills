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


if __name__ == "__main__":
    unittest.main()
