import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import steward_workbook as sw

# Verify runs against a legacy Chinese workbook and ledger, which must keep passing unchanged.

SCRIPTS = Path(__file__).resolve().parent
WORKBOOK = """# 测试工作簿

## 路线

- [x] 阶段 1：完成一
- [x] 阶段 2：完成二

## 关键决策

## 用户待办
"""


class VerifyTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.book = Path(temp.name) / "项目.md"
        self.ledger = self.book.with_name("要求帳.md")
        self.ledger.write_bytes((SCRIPTS / "fixtures/要求帳.md").read_bytes())
        self.with_link = WORKBOOK.replace("## 路线", "[要求帳](要求帳.md)\n\n## 路线")
        self.book.write_text(self.with_link)

    def run_cli(self, *flags, mode="verify"):
        proc = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / "steward_workbook.py"),
             "--mode", mode, "--file", str(self.book), *flags],
            capture_output=True, text=True, timeout=10,
        )
        self.assertFalse(proc.stderr, proc.stderr)
        return proc

    def cli(self, *flags, mode="verify"):
        proc = self.run_cli("--json", *flags, mode=mode)
        return proc.returncode, json.loads(proc.stdout)

    def test_compact_keeps_open_work_numbering_and_uncommitted_results(self):
        stages = ''.join(f'- [x] Stage {n}: delivered\n' for n in range(1, 7))
        todos = '| ID | Status | Item | Why only the user | Blocks |\n| --- | --- | --- | --- | --- |\n'
        todos += ''.join(f'| A-D{n} | done | item {n} | — | — |\n' for n in range(1, 6))
        todos += '| A-D0 | open | choose | direction: scope | Stage 7 |\n'
        self.book.write_text('# Delivery\n[要求帳](要求帳.md)\n## Route\n' + stages +
                             '- [ ] Stage 7: next ← waiting on user\n## Key decisions\n- retain\n## User to-dos\n' + todos)
        self.assertEqual(self.cli('--compact')[0], 0)
        git = ['git', '-C', str(self.book.parent)]
        subprocess.run(git + ['init', '-q'], check=True)
        subprocess.run(git + ['add', self.book.name], check=True)
        subprocess.run(git + ['-c', 'user.name=Test', '-c', 'user.email=test@example.org',
                              'commit', '-qm', 'baseline'], check=True)
        before = self.book.read_text().replace('Stage 5: delivered', 'Stage 5: amended')
        self.book.write_text(before.replace('waiting on user', 'after Stage 6: output'))
        rc, result = self.cli('--compact')
        self.assertEqual(result['failed_step'], 'reconcile')
        self.assertIn('Stage 6: delivered', self.book.read_text())
        self.book.write_text(before)
        self.assertEqual(self.cli('--compact', '--dry-run')[1]['steps']['compact']['removed'], 3)
        self.assertEqual(self.book.read_text(), before)
        self.assertEqual(self.cli('--compact')[0], 0)
        after = self.book.read_text()
        for retained in ('Stage 5: amended', 'Stage 7', 'A-D5', 'A-D0', '- retain'):
            self.assertIn(retained, after)
        for gone in ('Stage 4:', 'Stage 6:', 'A-D4'):
            self.assertNotIn(gone, after)
        self.assertEqual(self.cli('--compact')[1]['steps']['compact']['removed'], 0)

    def test_summary_reports_success_and_reconcile_problems(self):
        proc = self.run_cli("--dry-run")
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(len(proc.stdout.splitlines()), 1)
        self.assertIn("ok, 0 problems", proc.stdout)

        self.book.write_text(self.with_link.replace("- [x]", "- [ ]", 1))
        proc = self.run_cli("--dry-run")
        problems = self.cli("--dry-run")[1]["steps"]["reconcile"]["problems"]
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(len(proc.stdout.splitlines()), 1)
        self.assertIn(f"failed (reconcile), {len(problems)} problems", proc.stdout)

    def test_bad_todo_row_reports_original_line_without_writing(self):
        row = "| 待办 | 缺列 |"
        self.book.write_text(self.with_link + f"\n| 状态 | 事项 | 挡住 |\n| --- | --- | --- |\n{row}\n")
        before = self.book.read_text()
        lineno = before.splitlines().index(row) + 1
        proc = self.run_cli()
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(len(proc.stdout.splitlines()), 1)
        self.assertIn("failed (format)", proc.stdout)
        self.assertIn(f"Line {lineno}:", proc.stdout)
        self.assertIn(row, proc.stdout)
        self.assertEqual(self.book.read_text(), before)

    def test_dry_run_uses_formatted_text_without_writing(self):
        before = self.book.read_bytes()
        rc, res = self.cli("--dry-run")
        self.assertEqual(rc, 0, res)
        self.assertEqual(list(res["steps"]), ["format", "check", "ledger-check", "reconcile"])
        self.assertTrue(res["steps"]["format"]["changed"])
        self.assertEqual(self.book.read_bytes(), before)
        self.assertEqual(len(res["steps"]["format"]["warnings"]), 1)
        self.assertIn("2 items", res["steps"]["format"]["warnings"][0])
        rc, res = self.cli("--verbose-warnings")
        self.assertEqual(rc, 0, res)
        self.assertEqual(len(res["steps"]["format"]["warnings"]), 2)
        self.assertNotEqual(self.book.read_bytes(), before)
        self.assertEqual(self.cli("--dry-run")[1]["steps"]["format"]["changed"], False)

    def test_explicit_ledger_overrides_absent_header_link(self):
        self.book.write_text(WORKBOOK)
        rc, res = self.cli("--dry-run")
        self.assertNotEqual(rc, 0)
        self.assertEqual(res["failed_step"], "check")
        self.assertEqual(list(res["steps"]), ["format", "check"])
        rc, res = self.cli("--dry-run", "--ledger", str(self.ledger))
        self.assertEqual(rc, 0, res)

    def test_invalid_ledger_stops_before_reconcile(self):
        self.ledger.write_text("not a requirement ledger")
        rc, res = self.cli("--dry-run")
        self.assertNotEqual(rc, 0)
        self.assertEqual(res["failed_step"], "ledger-check")
        self.assertNotIn("reconcile", res["steps"])

    def test_reconcile_failure_returns_nonzero(self):
        self.book.write_text(self.with_link.replace("- [x]", "- [ ]", 1))
        rc, res = self.cli("--dry-run")
        self.assertNotEqual(rc, 0)
        self.assertEqual(res["failed_step"], "reconcile")
        self.assertIn("no_state", [p["kind"] for p in res["steps"]["reconcile"]["problems"]])

    def test_format_folds_only_known_warnings(self):
        with patch.object(sw, "format_timeline", return_value=(
                self.with_link, ["阶段 1: historical completion time unverified", "unexpected warning"])):
            _, res = sw.format_workbook(self.book, dry_run=True)
        self.assertIn("unexpected warning", res["warnings"])
        self.assertIn("1 items", res["warnings"][1])

    def test_format_cli_reports_missing_file_as_failure(self):
        self.book.unlink()
        rc, res = self.cli(mode="format")
        self.assertNotEqual(rc, 0)
        self.assertFalse(res["ok"])
