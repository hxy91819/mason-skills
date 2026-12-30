"""Pure decisions for a project adapter. No BB, filesystem or network writes."""
import json
import re


def health(required, latest):
    """latest maps check names to comparable, current results for this branch."""
    checks = set(required)
    if any(value == "failed" for value in latest.values()):
        return "red"
    if checks and all(latest.get(name) == "passed" for name in checks):
        return "green"
    return "unknown"


def recovery(thread, *, owner_verified, paused, attempted):
    """Return (action, turn ID). Persist retry intent under lock before retrying."""
    if paused:
        return "hold", None
    if not owner_verified or not thread or thread.get("archivedAt") or thread.get("deletedAt"):
        return "inspect", None
    if thread.get("status") in ("idle", "active"):
        return "observe", None
    failed = thread.get("failedTurn") or {}
    if failed.get("retryQueued") or thread.get("queuedMessageCount"):
        return "observe", None
    turn = failed.get("turnRequestId")
    if (thread.get("status") == "error" and not attempted
            and thread.get("queuedMessageCount") == 0 and failed.get("retryQueued") is False
            and isinstance(turn, str) and turn.strip()):
        return "retry", turn
    return "inspect", None


def _unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate review field")
        obj[key] = value
    return obj


def review_passed(raw, *, mr, tested, remote, current):
    """Check review binding only. Verify reviewer, actual CI and merge gates separately."""
    if not isinstance(raw, str) or not isinstance(mr, str) or not mr.strip():
        return False
    if not isinstance(tested, str) or not re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", tested):
        return False
    try:
        row = json.loads(raw, object_pairs_hook=_unique)
    except (ValueError, RecursionError):
        return False
    fields = {"mr", "head_sha", "verdict", "violations", "undecided", "evidence"}
    if not isinstance(row, dict) or set(row) != fields:
        return False
    evidence = row["evidence"]
    return (row["mr"] == mr and row["head_sha"] == tested == remote == current
            and row["verdict"] == "PASS" and row["violations"] == [] and row["undecided"] == []
            and isinstance(evidence, list) and bool(evidence)
            and all(isinstance(item, str) and item.strip() for item in evidence))
