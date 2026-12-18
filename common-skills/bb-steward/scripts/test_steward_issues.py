from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class IssueTests(unittest.TestCase):
    def test_handoff_and_active_view(self):
        with tempfile.TemporaryDirectory() as root:
            workbook = Path(root) / 'upgrade.md'
            workbook.write_text('# Upgrade')
            script = Path(__file__).with_name('steward_issues.py')

            def run(*args):
                return subprocess.check_output([sys.executable, str(script), '--file', str(workbook), *args],
                                               text=True).strip()

            brief = Path(run('new', 'Host availability'))
            brief.write_text(brief.read_text() + 'Evidence from the rollout\n')
            self.assertIn('I001', run('list'))
            run('set', 'I001', 'transferred', '--owner', 'Operations')
            self.assertEqual(run('list'), '')
            self.assertIn('Operations', run('list', '--all'))
            self.assertIn('Evidence from the rollout', brief.read_text())
            self.assertEqual(Path(run('new', 'Coverage')).stem, 'I002')
            run('set', 'I002', 'execution')
            self.assertIn('Coverage', run('list'))
            for status in ('deferred', 'stopped', 'unrelated', 'resolved'):
                run('set', 'I002', status)
                self.assertEqual(run('list'), '')
                self.assertIn(status, run('list', '--all'))
            self.assertEqual(workbook.read_text(), '# Upgrade')
