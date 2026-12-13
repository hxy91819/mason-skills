import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/scorecard.py"


class ScorecardTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.plan = Path(tmp.name) / "plan.json"
        self.runs = Path(tmp.name) / "runs.jsonl"
        self.plan.write_text(json.dumps(dict(tasks=["common", "rare"], repeats=3,
                                             conditions=["A", "B", "C"], margin=2)))
        self.rows = [dict(task=task, condition=arm, rep=i, valid=True,
                          score=90 + i if arm == "A" else 88 + i,
                          critical=task == "rare" and arm == "C" and i == 2)
                     for task in ("common", "rare") for arm in "ABC" for i in (1, 2, 3)]

    def invoke(self, rows):
        self.runs.write_text("\n".join(map(json.dumps, rows)))
        return subprocess.run([sys.executable, SCRIPT, self.plan, self.runs],
                              capture_output=True, text=True)

    def test_critical_failure_visible_even_with_same_median(self):
        result = self.invoke(reversed(self.rows))
        self.assertEqual(result.returncode, 0, result.stderr)
        tasks = json.loads(result.stdout)["tasks"]
        self.assertTrue(tasks["common"]["comparisons"][0]["reaches_margin"])
        self.assertEqual(tasks["rare"]["comparisons"][1]["median_delta"], 0)
        self.assertEqual(tasks["rare"]["groups"]["C"]["critical_reps"], [2])
        self.assertEqual(tasks["common"]["groups"]["C"]["critical_reps"], [])
        self.assertIsNone(tasks["common"]["groups"]["C"]["median_tokens"])

    def test_bad_evidence_cannot_produce_a_scorecard(self):
        for replacement in ([], [self.rows[0]], [dict(self.rows[-1], valid=False)],
                            [dict(self.rows[-1], score=101)], [dict(self.rows[-1], critical="no")]):
            with self.subTest(replacement=replacement):
                result = self.invoke(self.rows[:-1] + replacement)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(result.stdout)
