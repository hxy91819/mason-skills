import json
import unittest

from policy import health, recovery, review_passed


class PatrolTest(unittest.TestCase):
    def test_only_complete_evidence_is_green(self):
        required = ["pipeline", "unit"]
        self.assertEqual(health([], {}), "unknown")
        self.assertEqual(health(required, {}), "unknown")
        self.assertEqual(health(required, {"unit": "passed"}), "unknown")
        for result in ("skipped", "cancelled", "stale", "unknown"):
            self.assertEqual(health(required, {"unit": result, "pipeline": "passed"}), "unknown")
        self.assertEqual(health(required, {"pipeline": "failed"}), "red")
        self.assertEqual(health(required, dict.fromkeys(required, "passed")), "green")

    def test_only_one_unqueued_failure_can_resume(self):
        failed = dict(turnRequestId="turn", retryQueued=False)
        thread = dict(status="error", queuedMessageCount=0, failedTurn=failed)
        opts = dict(owner_verified=True, paused=False, attempted=False)
        self.assertEqual(recovery(thread, **opts), ("retry", "turn"))
        for change in [dict(paused=True), dict(attempted=True), dict(owner_verified=False)]:
            self.assertIsNone(recovery(thread, **(opts | change))[1])
        for change in [dict(status="idle"), dict(status="active"), dict(archivedAt=1),
                       dict(queuedMessageCount=1), dict(failedTurn={}),
                       dict(failedTurn=failed | dict(retryQueued=True))]:
            self.assertIsNone(recovery(thread | change, **opts)[1])
        self.assertEqual(recovery(None, **opts), ("inspect", None))

    def test_review_must_match_checked_head_and_have_evidence(self):
        sha = "a" * 40
        heads = dict(mr="repo!7", tested=sha, remote=sha, current=sha)
        row = dict(mr="repo!7", head_sha=sha, verdict="PASS", violations=[],
                   undecided=[], evidence=["proxy.py:42 holds slot through completion"])
        raw = json.dumps(row)
        self.assertTrue(review_passed(raw, **heads))
        for key in ["remote", "current", "tested"]:
            self.assertFalse(review_passed(raw, **(heads | {key: "b" * 40})))
        for change in [dict(mr="repo!8"), dict(head_sha=sha[:8]), dict(verdict="FAIL"),
                       dict(violations=["skip"]), dict(undecided=["intent"]), dict(evidence=[]),
                       dict(evidence=[" "]), dict(evidence=[1]), dict(violations=False)]:
            self.assertFalse(review_passed(json.dumps(row | change), **heads))
        for payload in ["PASS", "{}", raw + raw, '{"verdict":"FAIL",' + raw[1:]]:
            self.assertFalse(review_passed(payload, **heads))
