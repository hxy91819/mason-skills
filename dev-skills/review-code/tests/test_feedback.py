import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/review-feedback"


class FeedbackTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.env = dict(
            os.environ,
            HOME=tmp.name,
            PATH=tmp.name + os.pathsep + os.environ["PATH"],
            BB_DISPATCH_LEDGER_PATH=str(self.home / "dispatch.json"),
        )
        self.file = self.home / ".local/share/review-code/feedback.jsonl"
        bb = self.home / "bb"
        bb.write_text("""#!/bin/sh
echo '{"thread":{"providerId":"host","projectId":"proj","parentThreadId":"parent"},"executionOptions":{"model":"primary"}}'
""")
        bb.chmod(0o700)
        self.dispatch()

    def dispatch(self, age=0):
        entries = [
            dict(
                id=t,
                parent_thread="parent",
                project="proj",
                ts=int(time.time()) - age * 86400,
                provider="vendor",
                model="reviewer",
                difficulty="medium",
            )
            for t in ("a", "b", "c")
        ]
        (self.home / "dispatch.json").write_text(json.dumps(dict(entries=entries)))

    def call(self, *args, data=None, error=False):
        r = subprocess.run(
            [sys.executable, SCRIPT, *args],
            input=json.dumps(data),
            text=True,
            env=self.env,
            capture_output=True,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        if error:
            self.assertIn("warning", r.stderr)
        else:
            self.assertFalse(r.stderr)
            return json.loads(r.stdout)

    def test_review_and_user_reversal(self):
        items = [
            ["多做｜1｜a:1｜重复校验", "reject", "下游可独立调用"],
            ["多做｜2｜b:1｜多余分支", "accept", "兼容范围待定", "ask"],
        ]
        for _ in range(2):
            self.call("record", "a", "extra", data=items)
        self.call("record", "b", "missing", data=[])
        self.assertEqual(self.call("summary")["totals"]["pending"], 1)
        for _ in range(2):
            self.call("decide", "a:2", "reject", "保留兼容")
        self.call("record", "a", "extra", data=items)
        rows = [json.loads(s) for s in self.file.read_text().splitlines()]
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["model"], "reviewer")
        self.assertEqual(rows[0]["parent_model"], "primary")
        self.assertEqual(rows[0]["items"][1]["recommend"], "accept")
        self.assertEqual(rows[0]["items"][1]["result"], "reject")
        self.assertEqual(self.file.stat().st_mode & 0o777, 0o600)
        self.assertEqual(
            self.call("summary")["totals"],
            dict(reviews=2, clean=1, agent_reject=1, user_reject=1, user_reversals=1),
        )

    def test_read_only_summary_and_failure(self):
        self.assertEqual(self.call("summary")["groups"], [])
        self.call("record", "unknown", "extra", data=[], error=True)
        self.assertFalse(self.file.exists())
        self.call(
            "record", "a", "extra", data=[[str(i), "reject", "already covered"] for i in range(10)]
        )
        self.assertTrue(self.call("summary")["groups"][0]["low_acceptance"])
        self.call("decide", "a:1", "accept", "different path")
        self.call("decide", "a:1", "reject", "confirmed")
        self.assertNotIn("user_reversals", self.call("summary")["totals"])

    def test_rollup_and_unknown_id(self):
        # Simulate an earlier recording by aging the stored timestamp.
        self.dispatch()
        self.call("record", "a", "extra", data=[["finding", "reject", "duplicate"]])
        old = json.loads(self.file.read_text())
        old["ts"] -= 100 * 86400
        self.file.write_text(json.dumps(old) + "\n")
        self.dispatch(100)
        self.call("record", "a", "extra", data=[], error=True)
        self.dispatch()
        self.call("record", "b", "missing", data=[])
        self.call("record", "c", "migration", data=[])
        before = self.file.read_bytes()
        self.call("decide", "unknown:1", "accept", "ok", error=True)
        self.call("record", "b", "missing", data=[["bad"]], error=True)
        self.assertEqual(self.call("summary")["totals"]["reviews"], 3)
        self.assertEqual(self.call("summary", "--days", "30")["totals"]["reviews"], 2)
        self.assertNotIn(b"finding", self.file.read_bytes())
        self.assertEqual(before, self.file.read_bytes())
