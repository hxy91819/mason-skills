import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/removals.py"


class RemovalsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.git("init", "-q")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")

    def git(self, *args):
        return subprocess.check_output(["git", "-c", "commit.gpgsign=false", *args], cwd=self.root)

    def commit(self):
        self.git("add", ".")
        self.git("commit", "-qm", "fixture")

    def test_removed_ranges_include_moves_and_unusual_names_without_exposing_contents(self):
        rule = self.root / "a\tline\nbreak"
        rule.write_text("first\nremoved text\nlast\n")
        (self.root / "original").write_text("retained")
        (self.root / "hidden").write_bytes(b"\0before")
        (self.root / "entry").symlink_to("original")
        self.commit()
        rule.write_text("first\nlast\n")
        (self.root / "original").rename(self.root / "moved")
        (self.root / "entry").unlink()
        (self.root / "hidden").write_bytes(b"\0after")
        self.commit()
        before = self.git("status", "--porcelain")
        raw = subprocess.check_output([sys.executable, SCRIPT, "HEAD^", "HEAD"], cwd=self.root)
        report = json.loads(raw)
        self.assertEqual(report["by_kind"], {"deleted": 2, "edited": 1, "opaque": 1})
        rows = {item["path"]: item for item in report["items"]}
        self.assertEqual(rows[rule.name]["old_lines"], [[2, 1]])
        self.assertEqual(rows["entry"]["old_mode"], "120000")
        self.assertIn("original", rows)
        self.assertNotIn(b"removed text", raw)
        self.assertEqual(before, self.git("status", "--porcelain"))
