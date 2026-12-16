"""BB steward watchdog: nudge throttling and escalation, failure retry and recovery, registration and automation,
event log and review."""
from pathlib import Path
import json
import contextlib
import os
import io
import subprocess
import sys
import tempfile
from typing import Any
import unittest
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
import steward_watch as watch

NOW = 1793000000.0
HOUR = 3600
TID = "thr_steward001"

GOOD = """# Goal

Updated: 2026-10-26

## Route

- [ ] Stage 1: layout cleanup ← waiting on user

## Key decisions

- none

## User to-dos

| Status | Item | Why only the user | Blocks | Raised |
| --- | --- | --- | --- | --- |
| open | Device acceptance | physical device: only the user has it | Stage 1 | 2026-10-26 |
"""
BROKEN = GOOD.replace("- [ ] Stage 1: layout cleanup ← waiting on user",
                      "- [ ] Stage 1: layout cleanup ← waiting on user\n- [ ] Stage 2: long-term plans")
SCHEDULED = GOOD.replace("## Key decisions", """- [ ] Stage 2: long-term plans ← scheduled 2026-11-30 10:00 <!-- internal metadata -->
- [x] Stage 3: completed

## Key decisions""")
ACTIONABLE = SCHEDULED.replace("scheduled 2026-11-30 10:00", "after Stage 99: external handoff")


class FakeBb:
    def __init__(self):
        self.infos = {}
        self.kids = {}
        self.tells = []
        self.retries = []
        self.fail_tell = False
        self.automations = {}
        self.created = []
        self.updated = []
        self.reparents = []
        self.cancelled = []
        self.titles = []
        self.logs = []
        self.log_calls = []
        self.plugin_calls = []
        self.spawned = []
        self.target_automations = {}
        self.retargeted = []

    def steward(self, command, **values):
        self.plugin_calls.append((command, values))
        return {}

    def set(self, tid=TID, status="idle", idle=2 * HOUR, now=NOW, **flags):
        info = {"id": tid, "status": status, "archived": False, "queued": False, "interaction": False,
                "background": False, "updated_at": now - idle, "parent": None}
        info.update(flags)
        self.infos[tid] = info

    def threads(self, ids):
        return {i: self.infos[i] for i in ids if i in self.infos}

    def children(self, parent, include_hidden=False):
        return self.kids.get(parent, [])

    def thread_tree(self):
        grouped = {}
        for info in self.infos.values():
            grouped.setdefault(info["parent"], []).append(info)
        return grouped

    def tell(self, thread, message):
        if self.fail_tell:
            raise watch.WatchError("send failed")
        self.tells.append((thread, message))

    def log(self, thread, after):
        self.log_calls.append(after)
        return [r for r in self.logs if r["seq"] > after][:10000]

    def spawn(self, prompt, **options):
        self.spawned.append((prompt, options))
        return "thr_spawned01"

    def reparent(self, thread, parent=None):
        self.reparents.append((thread, parent))

    def set_title(self, thread, title):
        self.titles.append((thread, title))
        self.infos.setdefault(thread, {})["title"] = title

    def retry_diagnostic(self, thread):
        return None

    def project_automations(self, project):
        return list(self.automations.values())

    def cancel_retry(self, thread):
        self.cancelled.append(thread)

    def retry(self, thread, reason):
        self.retries.append(thread)

    def automation_show(self, automation_id, project):
        return self.automations.get(automation_id)

    def automation_create(self, project, script):
        aid = f"auto_{len(self.created) + 1}"
        self.automations[aid] = {"execution": {"script": script}}
        self.created.append((project, script))
        return {"id": aid}

    def automation_update_script(self, automation_id, project, script):
        self.automations[automation_id]["execution"]["script"] = script
        self.updated.append(automation_id)

    def targeted_automations(self, thread):
        return list(self.target_automations.get(thread, []))

    def retarget_automation(self, automation_id, project, thread):
        self.retargeted.append((automation_id, project, thread))


class WatchTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.state_path = self.dir / "watch.json"
        self.workbook = self.dir / "workbook.md"
        self.workbook.write_text(BROKEN)
        self.bb = FakeBb()
        self.bb.set()
        self.state = watch.empty_state()
        self.state["stewards"][TID] = {"name": "A", "workbook": str(self.workbook)}

    def tearDown(self):
        self.tmp.cleanup()

    def tick(self, now, dry_run=False):
        results, _ = watch.run(self.state, self.state_path, self.bb, now=now, dry_run=dry_run)
        return results.get(TID, {})

    def report(self, now):
        return watch.report(watch.load_state(self.state_path), watch.read_events(self.state_path), now, 6 * 60)

    def test_retire_stops_checks_and_exposes_successor_without_messaging(self):
        successor = "thr_successor"
        self.state["stewards"][successor] = {"name": "New steward", "workbook": str(self.workbook)}
        self.bb.set(successor, status="active")
        result = watch.retire(self.state, self.bb, TID, self.state_path, "handed over", successor)
        self.assertTrue(result["removed"])
        saved = watch.load_state(self.state_path)
        self.assertNotIn(TID, saved["stewards"])
        rows = watch.roster(saved, self.bb)["stewards"]
        old = next(r for r in rows if r["thread"] == TID)
        self.assertEqual((old["lifecycle"], old["successor"]), ("retired", successor))
        watch.run(saved, self.state_path, self.bb, now=NOW)
        self.assertFalse(self.bb.tells)
        self.assertFalse(self.bb.retries)
        self.assertIn(TID, self.bb.cancelled)

    def test_retire_does_not_require_plugin_availability_and_is_repeatable(self):
        with mock.patch.object(self.bb, "steward", side_effect=watch.WatchError("offline")):
            watch.retire(self.state, self.bb, TID, self.state_path, "goal closed")
        saved = watch.load_state(self.state_path)
        self.assertNotIn(TID, saved["stewards"])
        self.assertIn(TID, saved["pending_plugin_unregistrations"])
        watch.retire(saved, self.bb, TID, self.state_path)
        self.assertEqual(saved["retired"][TID]["reason"], "goal closed")
        self.assertNotIn(TID, saved["pending_plugin_unregistrations"])

    def test_retire_lists_routing_lines_and_evidence_it_leaves_behind(self):
        project = self.dir / "project"
        workbook = project / ".local" / "steward" / "topic.md"
        (workbook.parent / "topic").mkdir(parents=True)
        workbook.write_text(BROKEN)
        (workbook.parent / "topic" / "run.log").write_text("12345")
        (project / "AGENTS.md").write_text("# Rules\n- Topic: workbook `.local/steward/topic.md`\n- Other\n")
        self.state["stewards"][TID]["workbook"] = str(workbook)
        result = watch.retire(self.state, self.bb, TID, self.state_path, "goal closed")
        self.assertEqual(result["cleanup"]["agents_md"], {"path": str(project / "AGENTS.md"), "lines": [2]})
        self.assertEqual(result["cleanup"]["evidence"], {"path": str(workbook.parent / "topic"), "bytes": 5})
        self.assertEqual(result["next"], watch.RETIRE_CLEANUP_NOTE)

    def test_retire_without_leftovers_adds_no_cleanup(self):
        result = watch.retire(self.state, self.bb, TID, self.state_path, "goal closed")
        self.assertNotIn("cleanup", result)
        self.assertNotIn("next", result)

    def test_retire_rejects_unknown_successor_before_removing_registration(self):
        with self.assertRaises(watch.WatchError):
            watch.retire(self.state, self.bb, TID, self.state_path, "handed over", "thr_unknown")
        self.assertIn(TID, self.state["stewards"])

    def test_roster_distinguishes_idle_retired_and_unknown_without_writes(self):
        before = json.dumps(self.state)
        self.assertEqual(watch.roster(self.state, self.bb, TID)["stewards"][0]["lifecycle"], "serving")
        self.assertEqual(watch.roster(self.state, self.bb, "thr_unknown")["stewards"][0]["lifecycle"], "unknown")
        self.assertEqual(json.dumps(self.state), before)
        self.assertFalse(self.state_path.exists())
        self.assertFalse(self.bb.tells)

    def test_handover_records_retired_route_and_reregister_restores_serving(self):
        new = "thr_new"
        watch.register(self.state, self.bb, TID, self.workbook, state_path=self.state_path,
                       manage_automation=False, now=NOW)
        self.bb.set(new)
        watch.register(self.state, self.bb, new, self.workbook, state_path=self.state_path,
                       manage_automation=False, now=NOW)
        self.assertEqual(self.state["retired"][TID]["successor"], new)
        watch.register(self.state, self.bb, TID, self.workbook, state_path=self.state_path,
                       manage_automation=False, now=NOW + 1)
        self.assertNotIn(TID, self.state["retired"])
        self.assertEqual(watch.roster(self.state, self.bb, TID)["stewards"][0]["lifecycle"], "serving")

    def test_nudges_once_then_waits_then_escalates_to_user(self):
        self.assertEqual(self.tick(NOW)["result"], "nudged")
        self.assertEqual(len(self.bb.tells), 1)
        thread, message = self.bb.tells[0]
        self.assertEqual(thread, TID)
        self.assertIn("Stage 2", message)
        self.assertIn("no state", message)
        self.assertIn("waiting on user", message)

        self.assertEqual(self.tick(NOW + HOUR)["result"], "problems")
        self.assertEqual(len(self.bb.tells), 1)

        self.assertEqual(self.tick(NOW + 2 * HOUR + 60)["result"], "nudged")
        self.assertEqual(len(self.bb.tells), 2)

        self.tick(NOW + 5 * HOUR)
        self.assertEqual(len(self.bb.tells), 3)  # The separate idle Route reminder can still wake the steward.
        self.assertIn("No descendant thread", self.bb.tells[-1][1])
        text = self.report(NOW + 5 * HOUR)
        self.assertIn("Needs the user's attention", text)
        self.assertIn('"Stage 2" (no_state) nudged 2 times and still open', text)

    def test_idle_route_does_not_repeat_unchanged_signature_and_reports_separately(self):
        self.workbook.write_text(ACTIONABLE)
        self.tick(NOW)
        self.state = watch.load_state(self.state_path)
        self.tick(NOW + 2 * HOUR - 1)
        self.assertFalse(self.bb.tells)
        self.tick(NOW + 2 * HOUR)
        self.state = watch.load_state(self.state_path)
        self.tick(NOW + 4 * HOUR)
        self.tick(NOW + 7 * HOUR)

        self.assertEqual(len(self.bb.tells), 1)
        recipient, message = self.bb.tells[0]
        self.assertEqual(recipient, TID)
        self.assertIn("Stage 1: layout cleanup ← waiting on user", message)
        self.assertIn("Stage 2: long-term plans ← after Stage 99: external handoff", message)
        self.assertIn("an external event and no BB child thread will report back", message)
        self.assertIn("scheduled MM-DD HH:MM <re-check what>", message)
        self.assertIn("schedule_passed", message)
        self.assertIn("Leave BB child-thread waits unchanged", message)
        self.assertNotIn("internal metadata", message)
        self.assertNotIn("Stage 3", message)
        events = watch.read_events(self.state_path)
        counts = watch.summary(self.state, events, NOW + 7 * HOUR, 7)["stewards"][TID]
        self.assertEqual((counts["idle_route_reminders"], counts.get("nudges", 0)), (1, 0))
        self.assertIn("idle Route reminder: 2 unfinished rows", self.report(NOW + 7 * HOUR))

    def test_changed_idle_route_signature_starts_a_fresh_two_hour_window(self):
        self.workbook.write_text(ACTIONABLE)
        self.tick(NOW)
        self.tick(NOW + 2 * HOUR)
        changed = ACTIONABLE.replace("after Stage 99", "after Stage 98")
        extra_row = "- [ ] Stage 4: another task ← after Stage 97: external handoff\n"
        for hours, text in ((5, changed),
                            (8, changed.replace("## Key decisions", extra_row + "\n## Key decisions")),
                            (11, GOOD.replace("## Key decisions", extra_row + "\n## Key decisions"))):
            with self.subTest(hours=hours):
                before = len(self.bb.tells)
                at = NOW + hours * HOUR
                self.workbook.write_text(text)
                self.tick(at)
                self.tick(at + 2 * HOUR - 1)
                self.assertEqual(len(self.bb.tells), before)
                self.tick(at + 2 * HOUR)
                self.assertEqual(len(self.bb.tells), before + 1)

    def test_idle_route_is_silent_when_waits_propagate_through_dependencies(self):
        text = SCHEDULED.replace("Stage 1", "N70").replace("Stage 2", "N80").replace(
            "## Key decisions", """- [ ] N72: chain end ← after N71: downstream output
- [ ] N71: follower ← after N70: acceptance
- [ ] N81: scheduled follower ← after N80: window output

## Key decisions""")
        self.workbook.write_text(text)
        self.tick(NOW)
        self.tick(NOW + 4 * HOUR)
        self.assertFalse(self.bb.tells)

        self.workbook.write_text(text.replace("after N70:", "after N7:"))
        self.tick(NOW + 5 * HOUR)
        self.tick(NOW + 7 * HOUR)
        self.assertEqual(len(self.bb.tells), 1)  # N7 does not match N70.

    def test_idle_route_is_silent_when_scheduled_time_has_not_arrived(self):
        self.workbook.write_text(SCHEDULED)
        self.tick(NOW)
        self.tick(NOW + 4 * HOUR)
        self.assertFalse(self.bb.tells)

    def test_idle_route_is_silent_when_closed_or_waiting_only_on_user(self):
        for text in (GOOD, GOOD.replace("- [ ]", "- [x]")):
            self.workbook.write_text(text)
            self.tick(NOW)
            self.tick(NOW + 4 * HOUR)
            self.assertFalse(self.bb.tells)

    def test_idle_route_ignores_unrelated_work_but_detects_deep_descendants(self):
        self.workbook.write_text(ACTIONABLE)
        self.bb.set("thr_unrelated", status="active")
        self.bb.set("thr_child", parent=TID, archived=True)
        for hours, flags in ((0, {"status": "active"}), (5, {"queued": True}), (10, {"background": True})):
            with self.subTest(flags=flags):
                self.bb.set("thr_grandchild", parent="thr_child")
                self.tick(NOW + hours * HOUR)
                self.bb.set("thr_grandchild", parent="thr_child", **flags)
                self.tick(NOW + (hours + 2) * HOUR)
                self.assertFalse(self.bb.tells)
        self.bb.set("thr_grandchild", parent="thr_child")
        self.tick(NOW + 12.5 * HOUR)
        self.tick(NOW + 14 * HOUR)
        self.assertFalse(self.bb.tells)
        self.tick(NOW + 14.5 * HOUR)
        self.assertEqual(len(self.bb.tells), 1)

    def test_recent_descendant_work_and_busy_steward_postpone_idle_route_reminder(self):
        self.workbook.write_text(ACTIONABLE)
        self.tick(NOW)
        self.bb.set("thr_child", parent=TID, now=NOW + 2 * HOUR, idle=15 * 60)
        self.tick(NOW + 2 * HOUR)
        self.assertFalse(self.bb.tells)
        self.bb.set(status="active")
        self.tick(NOW + 4 * HOUR)
        self.assertFalse(self.bb.tells)
        self.bb.set()
        self.tick(NOW + 4.5 * HOUR)
        self.tick(NOW + 6.5 * HOUR)
        self.assertEqual(len(self.bb.tells), 1)

    def test_idle_route_dry_run_and_failed_delivery(self):
        self.workbook.write_text(ACTIONABLE)
        self.tick(NOW)
        self.tick(NOW + 2 * HOUR, dry_run=True)
        self.assertFalse(self.bb.tells)
        self.state = watch.load_state(self.state_path)
        self.bb.fail_tell = True
        self.tick(NOW + 2 * HOUR)
        self.assertIn("reminder failed to send", self.report(NOW + 2 * HOUR))
        self.bb.fail_tell = False
        self.tick(NOW + 3 * HOUR)
        self.assertFalse(self.bb.tells)
        self.tick(NOW + 4 * HOUR)
        self.assertEqual(len(self.bb.tells), 1)

    def test_resolved_problem_records_outcome_and_resets_count(self):
        self.tick(NOW)
        self.workbook.write_text(GOOD)
        self.assertEqual(self.tick(NOW + HOUR)["result"], "ok")
        outcomes = [e for e in watch.read_events(self.state_path) if e["event"] == "nudge_outcome"]
        self.assertEqual(outcomes[-1]["resolved"], 1)
        self.assertEqual(self.state["stewards"][TID]["problems"], {})

        self.workbook.write_text(BROKEN)
        self.assertEqual(self.tick(NOW + 3 * HOUR)["result"], "nudged")
        self.assertEqual(self.state["stewards"][TID]["problems"]["no_state|Stage 2"]["count"], 1)

    def test_busy_or_just_finished_steward_is_left_alone(self):
        busy_cases: list[dict[str, Any]] = [
            {"status": "active"}, {"status": "starting"}, {"status": "stopping"}, {"status": "pending"},
            {"queued": True}, {"interaction": True}, {"background": True},
        ]
        for flags in busy_cases:
            self.bb.set(**flags)
            self.assertEqual(self.tick(NOW)["result"], "busy", flags)
        self.bb.set(idle=5 * 60)
        self.assertEqual(self.tick(NOW)["result"], "settling")
        self.assertEqual(self.bb.tells, [])
        self.assertEqual(self.bb.retries, [])

    def test_restarting_steward_keeps_its_outage_until_it_settles(self):
        self.workbook.write_text(GOOD)
        self.bb.set(status="error", idle=5 * 60)
        self.tick(NOW)
        self.bb.set(status="starting", idle=60, now=NOW + 5 * 60)
        self.assertEqual(self.tick(NOW + 5 * 60)["result"], "busy")
        self.assertIn("outage", self.state["stewards"][TID])
        self.assertEqual(self.bb.tells, [])

    def test_failed_turn_retries_with_backoff_escalates_and_announces_recovery(self):
        self.workbook.write_text(GOOD)
        self.bb.set(status="error", idle=5 * 60)
        self.assertEqual(self.tick(NOW)["result"], "failed")
        self.assertEqual(self.bb.retries, [TID])
        self.tick(NOW + 10 * 60)
        self.assertEqual(len(self.bb.retries), 1)
        self.tick(NOW + 31 * 60)
        self.assertEqual(len(self.bb.retries), 2)
        res = self.tick(NOW + 70 * 60)
        self.assertEqual(len(self.bb.retries), 2)
        self.assertIn("needs the user's attention", res["report"])
        self.assertIn("turns failing for", self.report(NOW + 70 * 60))

        self.bb.set(status="idle", idle=60, now=NOW + 80 * 60)
        res = watch.run(self.state, self.state_path, self.bb, now=NOW + 80 * 60)[0][TID]
        self.assertEqual(res["result"], "recovered")
        self.assertIn("kept failing", self.bb.tells[-1][1])
        self.assertNotIn("outage", self.state["stewards"][TID])
        self.assertEqual(self.tick(NOW + 3 * HOUR)["result"], "ok")
        self.assertEqual(len(self.bb.tells), 1)

    def test_archived_or_deleted_steward_is_unregistered(self):
        self.bb.set(archived=True)
        self.assertEqual(self.tick(NOW)["result"], "unregistered")
        self.assertNotIn(TID, self.state["stewards"])
        self.state["stewards"]["thr_gone000001"] = {"name": "X", "workbook": str(self.workbook)}
        results, _ = watch.run(self.state, self.state_path, self.bb, now=NOW)
        self.assertEqual(results["thr_gone000001"]["result"], "unregistered")
        self.assertEqual(self.state["stewards"], {})

    def test_unreadable_workbook_is_reported_to_the_steward(self):
        self.workbook.unlink()
        self.assertEqual(self.tick(NOW)["result"], "nudged")
        self.assertIn("cannot read the workbook", self.bb.tells[0][1])

    def test_dry_run_sends_nothing_and_writes_nothing(self):
        self.assertEqual(self.tick(NOW, dry_run=True)["result"], "nudged")
        self.assertEqual(self.bb.tells, [])
        self.assertFalse(self.state_path.exists())

    def test_exhausted_problem_is_not_resent_with_new_problems(self):
        self.tick(NOW)
        self.tick(NOW + 2 * HOUR + 60)
        self.assertEqual(len(self.bb.tells), 2)
        self.workbook.write_text(BROKEN.replace("- [ ] Stage 2: long-term plans", "- [ ] Stage 2: long-term plans\n- [ ] Stage 3: write docs"))
        self.assertEqual(self.tick(NOW + 5 * HOUR)["result"], "nudged")
        message = self.bb.tells[-1][1]
        self.assertIn("Stage 3", message)
        self.assertNotIn('"Stage 2"', message)
        self.assertEqual(self.state["stewards"][TID]["problems"]["no_state|Stage 2"]["count"], 2)

    def test_only_shown_problems_use_up_their_nudges(self):
        rows = "\n".join(f"- [ ] Stage {i}: item {i}" for i in range(2, 12))
        self.workbook.write_text(GOOD.replace("- [ ] Stage 1: layout cleanup ← waiting on user",
                                             "- [ ] Stage 1: layout cleanup ← waiting on user\n" + rows))
        self.tick(NOW)
        message = self.bb.tells[0][1]
        self.assertIn("2 more", message)
        counts = {k: v["count"] for k, v in self.state["stewards"][TID]["problems"].items()}
        self.assertEqual(sorted(counts.values()), [0, 0] + [1] * watch.MESSAGE_MAX_PROBLEMS)
        self.assertEqual(self.state["stewards"][TID]["pending_nudge"]["keys"],
                         [k for k, v in self.state["stewards"][TID]["problems"].items() if v["count"] == 1])

    def test_failed_send_is_not_repeated_on_the_next_tick(self):
        self.bb.fail_tell = True
        res = self.tick(NOW)
        self.assertIn("failed to send", res["report"])
        self.bb.fail_tell = False
        self.assertEqual(self.tick(NOW + 30 * 60)["result"], "problems")
        self.assertEqual(self.bb.tells, [])

    def test_remote_workbook_stale_thread_is_minor_while_other_children_run(self):
        repo = self.dir / "repo"
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        wb = repo / "docs" / "wb.md"
        wb.parent.mkdir(parents=True)
        wb.write_text(GOOD.replace("← waiting on user", "← in progress thr_oldchild01"))
        subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
        subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "wb"], check=True)
        subprocess.run(["git", "-C", str(repo), "branch", "main"], check=True)
        subprocess.run(["git", "-C", str(repo), "remote", "add", "origin", str(repo)], check=True)
        self.state["stewards"] = {}
        watch.register(self.state, self.bb, TID, str(wb), ref="origin/main", name="A", now=NOW, state_path=self.state_path)
        self.bb.set("thr_oldchild01", idle=3 * HOUR)
        self.bb.kids[TID] = [dict(self.bb.infos["thr_oldchild01"]), {**self.bb.infos[TID], "id": "thr_newchild01", "status": "active"}]
        self.assertEqual(self.tick(NOW)["result"], "ok")
        self.bb.kids[TID] = []
        self.assertEqual(self.tick(NOW + 3 * HOUR)["result"], "nudged")
        self.assertIn("thr_oldchild01 idle for", self.bb.tells[0][1])

    def test_register_from_a_worktree_reads_through_the_main_checkout(self):
        repo = self.dir / "repo"
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        (repo / "README").write_text("x")
        git = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t"]
        subprocess.run(git + ["add", "."], check=True)
        subprocess.run(git + ["commit", "-qm", "init"], check=True)
        tree = self.dir / "tree"
        subprocess.run(git + ["worktree", "add", "-q", "-b", "env", str(tree)], check=True)
        (tree / "docs").mkdir()
        (tree / "docs" / "wb.md").write_text(GOOD)
        subprocess.run(["git", "-C", str(tree), "add", "."], check=True)
        subprocess.run(["git", "-C", str(tree), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "wb"], check=True)
        subprocess.run(git + ["remote", "add", "origin", str(repo)], check=True)
        res = watch.register(self.state, self.bb, TID, str(tree / "docs" / "wb.md"), ref="origin/env", manage_automation=False, state_path=self.state_path)
        self.assertEqual(Path(res["repo"]).resolve(), repo.resolve())
        self.bb.set("thr_new00001")
        takeover = watch.register(self.state, self.bb, "thr_new00001", str(repo / "docs" / "wb.md"),
                                  state_path=self.state_path, manage_automation=False, ref="origin/env")
        self.assertEqual(takeover["ref"], "origin/env")
        self.assertEqual(takeover["name"], res["name"])
        self.assertNotIn(TID, self.state["stewards"])
        self.assertEqual(takeover["handovers"][0]["old"], TID)
        subprocess.run(git + ["worktree", "remove", "--force", str(tree)], check=True)
        self.assertIn("Stage 1", watch.read_workbook(self.state["stewards"]["thr_new00001"]))

    def test_register_creates_automation_once_and_follows_script_moves(self):
        state = watch.empty_state()
        res = watch.register(state, self.bb, TID, str(self.workbook), project="proj_x",
                             script_path=Path("/a/steward_watch.py"), state_path=self.state_path)
        self.assertEqual(res["automation"]["status"], "created")
        self.assertEqual(self.bb.created, [("proj_x", f"exec python3 /a/steward_watch.py --state {self.state_path} run")])
        res = watch.register(state, self.bb, "thr_other0001", str(self.workbook), project="proj_y",
                             script_path=Path("/a/steward_watch.py"), state_path=self.state_path)
        self.assertEqual(res["automation"]["status"], "exists")
        res = watch.register(state, self.bb, TID, str(self.workbook), script_path=Path("/b/steward_watch.py"),
                             state_path=self.state_path)
        self.assertEqual(res["automation"]["status"], "updated")
        self.assertEqual(len(self.bb.created), 1)
        self.assertEqual(set(state["stewards"]), {TID})

    def test_register_marks_steward_title_once(self):
        self.bb.set(title="Take over the named discussion")
        first = watch.register(self.state, self.bb, TID, str(self.workbook),
                               manage_automation=False, state_path=self.state_path)
        self.assertEqual(first["title"], {"status": "marked", "title": "🎩 Take over the named discussion"})
        self.assertEqual(self.bb.titles, [(TID, "🎩 Take over the named discussion")])
        second = watch.register(self.state, self.bb, TID, str(self.workbook),
                                manage_automation=False, state_path=self.state_path)
        self.assertEqual(second["title"]["status"], "unchanged")
        self.assertEqual(len(self.bb.titles), 1)

    def test_watchdog_marks_missing_title_and_keeps_existing_mark(self):
        self.bb.set(title="Review the security goal and refine the plan")
        self.tick(NOW)
        self.assertEqual(self.bb.titles, [(TID, "🎩 Review the security goal and refine the plan")])
        self.assertEqual(self.bb.infos[TID]["title"], "🎩 Review the security goal and refine the plan")
        self.bb.titles.clear()
        self.tick(NOW + 60)
        self.assertEqual(self.bb.titles, [])

    def test_watchdog_dry_run_does_not_change_title(self):
        self.bb.set(title="Goal")
        self.tick(NOW, dry_run=True)
        self.assertEqual(self.bb.titles, [])

    def test_watchdog_leaves_empty_title_alone(self):
        self.bb.set(title=None)
        self.tick(NOW)
        self.assertEqual(self.bb.titles, [])

    def test_title_failure_does_not_stop_reconciliation(self):
        self.bb.set(title="Goal")
        self.bb.set_title = mock.Mock(side_effect=watch.WatchError("update failed"))
        self.assertEqual(self.tick(NOW)["result"], "nudged")
        events = [e for e in watch.read_events(self.state_path) if e["event"] == "warning"]
        self.assertIn("title", [e["source"] for e in events])

    def test_register_keeps_runtime_state_and_rejects_missing_workbook(self):
        self.tick(NOW)
        before = dict(self.state["stewards"][TID]["problems"])
        watch.register(self.state, self.bb, TID, str(self.workbook), name="A2", manage_automation=False, state_path=self.state_path)
        self.assertEqual(self.state["stewards"][TID]["problems"], before)
        self.assertEqual(self.state["stewards"][TID]["name"], "A2")
        with self.assertRaises(watch.WatchError):
            watch.register(self.state, self.bb, TID, str(self.dir / "missing.md"), manage_automation=False, state_path=self.state_path)

    def test_handover_lists_hidden_children_without_changing_reconciliation_lookup(self):
        bb = watch.Bb()
        with mock.patch.object(watch.sw, "bb_thread_list", return_value=[]) as listed:
            bb.children(TID)
            listed.assert_called_with("--parent-thread", TID)
            bb.children(TID, include_hidden=True)
            listed.assert_called_with("--parent-thread", TID, "--include-hidden")
        self.bb.children = mock.Mock(return_value=[])
        watch.register(self.state, self.bb, "thr_new00001", str(self.workbook),
                       state_path=self.state_path, manage_automation=False)
        self.bb.children.assert_called_once_with(TID, include_hidden=True)

    def test_handover_persists_first_filters_children_and_notifies_only_working_ones(self):
        old, new = TID, "thr_new00001"
        self.workbook.write_text(GOOD.replace("← waiting on user", "← in progress thr_failed0001"))
        watch.register(self.state, self.bb, old, str(self.workbook), name="Original", manage_automation=False, state_path=self.state_path)
        self.bb.set(new, parent=old)
        flags = [("thr_alive0001", {"status": "active"}), ("thr_busy00001", {"queued": True}),
                 ("thr_recent001", {"idle": 60}),
                 ("thr_failed0001", {"status": "error"}), ("thr_stopped001", {}),
                 ("thr_archived01", {"status": "active", "archived": True}),
                 ("thr_interact01", {"interaction": True})]
        for tid, kwargs in flags:
            self.bb.set(tid, **kwargs)
        self.bb.kids[old] = [self.bb.infos[tid] for tid, _ in flags] + [self.bb.infos[new]]
        real_reparent = self.bb.reparent
        def reparent(tid, parent=None):
            saved = watch.load_state(self.state_path)
            self.assertEqual(set(saved["stewards"]), {new})
            real_reparent(tid, parent)
            if tid == "thr_alive0001":
                raise watch.WatchError("move failed")
        self.bb.reparent = reparent
        res = watch.register(self.state, self.bb, new, str(self.workbook), now=NOW,
                             state_path=self.state_path, manage_automation=False)
        self.assertEqual(res["name"], "Original")
        self.assertEqual(self.bb.reparents, [(new, None), ("thr_alive0001", new), ("thr_busy00001", new),
                                             ("thr_recent001", new), ("thr_failed0001", new),
                                             ("thr_stopped001", new), ("thr_interact01", new)])
        self.assertEqual([cid for cid, _ in self.bb.tells[:-1]],
                         ["thr_busy00001", "thr_interact01"])
        for _, notice in self.bb.tells[:-1]:
            self.assertIn(new, notice)
            self.assertIn("approval", notice)
        self.assertEqual(self.bb.cancelled, [old])
        self.assertIn(watch.HANDOVER_TAG, self.bb.tells[-1][1])
        self.assertIn("@thread:" + new, self.bb.tells[-1][1])
        self.assertFalse(next(step for step in res["handovers"][0]["steps"] if step["step"] == "reparent:thr_alive0001")["ok"])
        evs = watch.read_events(self.state_path)
        self.assertEqual(evs[-1]["event"], "handover")
        self.assertIn("takeover", watch.report(self.state, evs, NOW, 10))
        self.assertEqual(watch.summary(self.state, evs, NOW, 7)["stewards"][new]["handovers"], 1)
        self.bb.reparents.clear()
        self.bb.cancelled.clear()
        self.bb.tells.clear()
        res = watch.register(self.state, self.bb, new, str(self.workbook), state_path=self.state_path, manage_automation=False)
        self.assertEqual(res["handovers"], [])
        self.assertEqual((self.bb.reparents, self.bb.cancelled, self.bb.tells), ([], [], []))

    def test_handover_failures_do_not_block_other_steps_and_archived_is_not_notified(self):
        self.bb.set(archived=True)
        self.bb.set("thr_new00001")
        self.bb.children = mock.Mock(side_effect=watch.WatchError("children down"))
        self.bb.cancel_retry = mock.Mock(side_effect=watch.WatchError("cancel down"))
        res = watch.register(self.state, self.bb, "thr_new00001", str(self.workbook), state_path=self.state_path, manage_automation=False)
        self.assertEqual(set(self.state["stewards"]), {"thr_new00001"})
        self.bb.cancel_retry.assert_called_once_with(TID)
        self.assertFalse(any(step["step"] == "notify" for step in res["handovers"][0]["steps"]))
        self.assertEqual(self.bb.tells, [])

    def test_model_baselines_changes_returns_dedup_and_busy_observation(self):
        self.bb.set(status="active")
        def requested(seq, model="opus", reasoning="high"):
            return {"seq": seq, "type": "client/turn/requested", "data": {"execution": {"model": model, "reasoningLevel": reasoning}}}
        self.bb.logs = [requested(1), {"seq": 2, "type": "thread/identity", "data": {"providerThreadId": "session"}}]
        with mock.patch.object(watch, "claude_model", return_value="opus") as reader:
            self.tick(NOW)
            self.assertEqual(self.bb.tells, [])
            self.assertEqual(self.state["stewards"][TID]["model_observation"]["seq"], 2)
            self.bb.logs.append(requested(3, reasoning="low"))
            reader.return_value = "older-opus"
            self.tick(NOW + 60)
            self.assertEqual(len(self.bb.tells), 2)
            self.assertTrue(all("Tell the user in this turn's reply" in msg for _, msg in self.bb.tells))
            self.bb.logs.append(requested(4))
            reader.return_value = "opus"
            self.tick(NOW + 120)
            self.bb.logs.append(requested(5, reasoning="low"))
            reader.return_value = "older-opus"
            self.tick(NOW + 180)
            self.assertEqual(len(self.bb.tells), 2)
            self.assertEqual(self.bb.log_calls, [0, 2, 3, 4])
        changes = [e for e in watch.read_events(self.state_path) if e["event"] == "model_change"]
        self.assertEqual(len(changes), 6)
        self.assertEqual(sum(e["returned"] for e in changes), 2)
        self.assertIn("model change", self.report(NOW + 180))
        self.assertEqual(watch.summary(self.state, changes, NOW + 180, 7)["stewards"][TID]["model_changes"], 6)

    def test_model_errors_warn_but_allow_reconcile(self):
        self.bb.log = mock.Mock(side_effect=watch.WatchError("unreadable"))
        self.assertEqual(self.tick(NOW)["result"], "nudged")
        self.assertTrue(any(e["event"] == "warning" for e in watch.read_events(self.state_path)))

    def test_actual_model_still_read_when_bb_log_is_unavailable(self):
        self.bb.log = mock.Mock(side_effect=watch.WatchError("unreadable"))
        with mock.patch.object(watch, "claude_model", return_value="actual") as reader:
            observed, values, warnings = watch.read_models(self.bb, TID, {"seq": 5, "providerThreadId": "session", "compactions": 0, "user_messages": []})
        reader.assert_called_once_with("session")
        self.assertEqual(values["actual"], "actual")
        self.assertEqual(observed["seq"], 5)
        self.assertTrue(warnings)

    def test_handover_unreadable_workbook_does_not_block_cancel_and_notification(self):
        self.workbook.unlink()
        res = watch.register(self.state, self.bb, "thr_new00001", str(self.workbook), state_path=self.state_path, manage_automation=False)
        steps = {step["step"]: step for step in res["handovers"][0]["steps"]}
        self.assertFalse(steps["workbook"]["ok"])
        self.assertTrue(steps["cancel_retry"]["ok"])
        self.assertTrue(steps["notify"]["ok"])

    def test_model_scan_pages_and_claude_tail_ignores_synthetic(self):
        self.bb.logs = [{"seq": i, "type": "ignored"} for i in range(1, 20002)]
        self.bb.logs[-1].update(type="client/turn/requested", data={"execution": {"model": "opus"}})
        with mock.patch.object(watch, "claude_model", side_effect=watch.WatchError("not Claude")):
            observed, values, warnings = watch.read_models(self.bb, TID, {})
        self.assertEqual(self.bb.log_calls, [0, 10000, 20000])
        self.assertEqual(observed["seq"], 20001)
        self.assertEqual(values["requested"]["model"], "opus")
        self.assertTrue(warnings)
        root = self.dir / "claude"
        path = root / "projects" / "project" / "session.jsonl"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({"type": "assistant", "message": {"model": "old"}}) + "\n" +
                        json.dumps({"type": "assistant", "message": {"model": "real", "content": "x" * 70000}}) + "\n" +
                        json.dumps({"type": "assistant", "message": {"model": "<synthetic>"}}) + "\n{partial")
        with mock.patch.dict("os.environ", {"CLAUDE_CONFIG_DIR": str(root)}):
            self.assertEqual(watch.claude_model("session"), "real")

    def test_non_claude_steward_skips_session_lookup_and_change_message_is_readable(self):
        self.bb.set(status="active", provider="pi")
        def requested(seq, reasoning):
            return {"seq": seq, "type": "client/turn/requested", "data": {"execution": {"model": "opus", "reasoningLevel": reasoning}}}
        self.bb.logs = [requested(1, "high")]
        with mock.patch.object(watch, "claude_model") as reader:
            self.tick(NOW)
            self.bb.logs.append(requested(2, "low"))
            self.tick(NOW + 60)
        reader.assert_not_called()
        self.assertFalse(any(e["event"] == "warning" for e in watch.read_events(self.state_path)))
        self.assertEqual(len(self.bb.tells), 1)
        self.assertIn("opus (high) to opus (low)", self.bb.tells[0][1])
        self.assertIn("open a new thread to take over", self.bb.tells[0][1])

    def user_said(self, seq, at, text="please check this"):
        return {"seq": seq, "type": "client/turn/requested", "createdAt": at * 1000,
                "data": {"initiator": "user", "input": [{"type": "text", "text": text}]}}

    def with_ledger(self, age):
        ledger = self.dir / "workbook-requirements.md"
        ledger.write_text("# Requirement ledger\n")
        os.utime(ledger, (NOW - age, NOW - age))
        self.workbook.write_text(GOOD.replace("Updated: 2026-10-26", "Updated: 2026-10-26; [Requirements ledger](workbook-requirements.md)"))
        return ledger

    def test_each_new_compaction_asks_for_reread_and_fourth_asks_user_to_hand_over(self):
        self.workbook.write_text(GOOD)
        compacted = lambda seq: {"seq": seq, "type": "thread/compacted", "data": {}}
        self.bb.logs = [compacted(1), compacted(2)]
        self.tick(NOW)
        self.assertEqual(self.bb.tells, [])  # compactions before registration only set the baseline
        self.bb.set(status="active")
        self.bb.logs.append(compacted(3))
        self.tick(NOW + 60)
        self.tick(NOW + 120)
        self.assertEqual(len(self.bb.tells), 1)
        self.assertIn("re-read bb-steward's SKILL.md", self.bb.tells[0][1])
        self.assertNotIn("spawn --goal", self.bb.tells[0][1])
        self.bb.logs.append(compacted(4))
        self.tick(NOW + 180)
        self.assertIn("compacted 4 times", self.bb.tells[-1][1])
        self.assertIn("Handover is pre-authorized", self.bb.tells[-1][1])
        self.assertIn("spawn --goal", self.bb.tells[-1][1])
        self.bb.logs.append(compacted(5))
        self.tick(NOW + 240)
        self.assertNotIn("spawn --goal", self.bb.tells[-1][1])  # after a reminder, wait 2 more
        self.bb.logs.append(compacted(6))
        self.tick(NOW + 300)
        self.assertIn("compacted 6 times", self.bb.tells[-1][1])
        self.assertIn("suggest a new thread take over", self.report(NOW + 300))
        res = watch.summary(self.state, watch.read_events(self.state_path), NOW + 300, 7)
        self.assertEqual(res["stewards"][TID]["compactions"], 4)
        self.assertIn("long_lived_steward", [h["hook"] for h in res["hooks"]])

    def test_old_registration_is_rescanned_once_and_long_lived_steward_is_flagged(self):
        self.workbook.write_text(GOOD)
        self.state["stewards"][TID]["model_observation"] = {"seq": 9}
        self.bb.logs = [{"seq": i, "type": "thread/compacted", "data": {}} for i in range(1, 10)]
        self.tick(NOW)
        self.tick(NOW + 60)
        self.assertEqual(self.bb.log_calls, [0, 9])
        self.assertEqual(len(self.bb.tells), 1)
        self.assertIn("compacted 9 times", self.bb.tells[0][1])
        self.assertNotIn("just compacted", self.bb.tells[0][1])

    def test_user_messages_without_ledger_update_are_nudged_until_ledger_moves(self):
        ledger = self.with_ledger(age=6 * HOUR)
        self.bb.logs = [self.user_said(i, NOW - 5 * HOUR + i) for i in range(1, 5)]
        self.bb.logs.append(self.user_said(5, NOW - 4 * HOUR, f"{watch.TAG} reconcile"))
        self.assertEqual(self.tick(NOW)["result"], "ok")  # script messages are not user requests: only 4
        self.bb.logs.append(self.user_said(6, NOW - 4 * HOUR))
        self.assertEqual(self.tick(NOW + 60)["result"], "nudged")
        self.assertIn('"Requirement ledger"', self.bb.tells[0][1])
        self.assertIn("5 messages", self.bb.tells[0][1])
        os.utime(ledger, (NOW + 100, NOW + 100))
        self.assertEqual(self.tick(NOW + 120)["result"], "ok")

    def test_recent_messages_are_not_nudged(self):
        self.with_ledger(age=6 * HOUR)
        self.bb.logs = [self.user_said(i, NOW - HOUR + i) for i in range(1, 9)]
        self.assertEqual(self.tick(NOW)["result"], "ok")  # the earliest is under 3 hours old

    def test_history_ledger_and_missing_ledger_link_are_not_nudged(self):
        self.with_ledger(age=6 * HOUR)
        standard = self.workbook.read_text()
        self.bb.logs = [self.user_said(i, NOW - 5 * HOUR + i) for i in range(1, 9)]
        self.workbook.write_text(standard.replace("[Requirements ledger]", "[Requirements ledger (history log)]"))
        self.assertEqual(self.tick(NOW)["result"], "ok")
        self.workbook.write_text(GOOD)
        self.assertEqual(self.tick(NOW + 60)["result"], "ok")
        self.workbook.write_text(standard)
        self.assertEqual(self.tick(NOW + 120)["result"], "nudged")  # same messages: nudged once the standard ledger is back

    def test_failed_first_rescan_is_retried_instead_of_becoming_a_zero_baseline(self):
        self.workbook.write_text(GOOD)
        self.state["stewards"][TID]["model_observation"] = {"seq": 9}
        self.bb.logs = [{"seq": i, "type": "thread/compacted", "data": {}} for i in range(1, 4)]
        working = self.bb.log
        self.bb.log = mock.Mock(side_effect=watch.WatchError("unreadable"))
        self.tick(NOW)
        self.assertEqual(self.state["stewards"][TID]["model_observation"], {"seq": 9})
        self.assertNotIn("compaction", self.state["stewards"][TID])
        self.bb.log = working
        self.tick(NOW + 60)
        self.assertEqual(self.state["stewards"][TID]["compaction"]["seen"], 3)
        self.assertEqual(self.bb.tells, [])

    def test_compaction_reminder_respects_dry_run_and_is_not_resent_after_failed_send(self):
        self.workbook.write_text(GOOD)
        self.tick(NOW)
        self.bb.logs = [{"seq": 1, "type": "thread/compacted", "data": {}}]
        self.tick(NOW + 60, dry_run=True)
        self.assertEqual(self.bb.tells, [])
        self.assertEqual(watch.load_state(self.state_path)["stewards"][TID]["compaction"]["seen"], 0)
        self.state = watch.load_state(self.state_path)
        self.bb.fail_tell = True
        self.tick(NOW + 120)
        self.bb.fail_tell = False
        self.tick(NOW + 180)
        self.assertEqual(self.bb.tells, [])
        events = [e for e in watch.read_events(self.state_path) if e["event"] == "compaction"]
        self.assertEqual([e["ok"] for e in events], [False])

    def test_git_ref_ledger_uses_its_own_last_commit_time(self):
        repo = self.dir / "repo"
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        git = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t"]
        def commit(name, text, at):
            (repo / name).write_text(text)
            subprocess.run(git + ["add", "."], check=True)
            stamp = f"{int(at)} +0000"
            subprocess.run(git + ["commit", "-qm", name], check=True,
                           env={**os.environ, "GIT_COMMITTER_DATE": stamp, "GIT_AUTHOR_DATE": stamp})
        commit("wb-requirements.md", "# Requirement ledger\n", NOW - 6 * HOUR)
        commit("wb.md", GOOD.replace("Updated: 2026-10-26", "Updated: 2026-10-26; [Requirements ledger](wb-requirements.md)"), NOW - HOUR)
        subprocess.run(git + ["branch", "-M", "main"], check=True)
        subprocess.run(git + ["remote", "add", "origin", str(repo)], check=True)
        watch.register(self.state, self.bb, TID, str(repo / "wb.md"), ref="origin/main", manage_automation=False,
                       state_path=self.state_path, now=NOW)
        self.bb.logs = [self.user_said(i, NOW - 5 * HOUR + i) for i in range(1, 60)]
        self.assertEqual(self.tick(NOW)["result"], "nudged")  # workbook committed an hour ago, ledger untouched for six hours
        self.assertIn("at least 50 messages", self.bb.tells[0][1])

    def test_handover_with_unreadable_old_log_marks_ledger_gap_step_failed(self):
        self.with_ledger(age=6 * HOUR)
        self.bb.log = mock.Mock(side_effect=watch.WatchError("unreadable"))
        res = watch.register(self.state, self.bb, "thr_new00001", str(self.workbook), state_path=self.state_path,
                             manage_automation=False, now=NOW)
        steps = {step["step"]: step for step in res["handovers"][0]["steps"]}
        self.assertFalse(steps["ledger_gap"]["ok"])
        self.assertTrue(steps["notify"]["ok"])

    def test_handover_reports_user_messages_the_old_steward_never_recorded(self):
        self.with_ledger(age=6 * HOUR)
        self.bb.logs = [self.user_said(i, NOW - 5 * HOUR + i) for i in range(1, 4)]
        res = watch.register(self.state, self.bb, "thr_new00001", str(self.workbook), state_path=self.state_path,
                             manage_automation=False, now=NOW)
        self.assertEqual(res["handovers"][0]["ledger_gap"]["messages"], 3)
        self.assertNotIn("compaction", self.state["stewards"]["thr_new00001"])
        self.assertIn("missing 3 user messages", self.report(NOW))

    def test_cancel_retry_without_pending_retry_counts_as_done(self):
        bb = watch.Bb()
        with mock.patch.object(bb, "_run", side_effect=watch.WatchError('bb provider-retry failed: {"code": "no_pending_retry"}')):
            bb.cancel_retry(TID)
        with mock.patch.object(bb, "_run", side_effect=watch.WatchError("bb provider-retry failed: plugin missing")):
            with self.assertRaises(watch.WatchError):
                bb.cancel_retry(TID)

    def test_user_relay_for_second_nudge_and_escalated_recovery(self):
        self.tick(NOW)
        self.tick(NOW + 2 * HOUR)
        self.assertIn("Tell the user in this turn's reply", self.bb.tells[-1][1])
        self.assertIn("nudged twice", self.bb.tells[-1][1])
        self.workbook.write_text(GOOD)
        self.bb.set(status="error", idle=2 * HOUR)
        self.tick(NOW + 3 * HOUR)
        self.bb.set()
        self.tick(NOW + 4 * HOUR)
        self.assertIn("Tell the user in this turn's reply", self.bb.tells[-1][1])
        self.assertNotIn("Tell the user", watch.recovery_message({"since": NOW, "retries": 1}))

    def test_event_log_keeps_newest_half_when_over_cap(self):
        with mock.patch.object(watch, "EVENTS_MAX_BYTES", 2000):
            for i in range(100):
                watch.append_events(self.state_path, [watch.event(NOW + i, TID, "check", result="ok", i=i)])
        events = watch.read_events(self.state_path)
        self.assertLess(len(events), 100)
        self.assertEqual(events[-1]["i"], 99)

    def test_summary_flags_ignored_nudges_and_frequent_outages(self):
        events = []
        for i in range(3):
            events.append(watch.event(NOW + i, TID, "nudge", count=1))
            events.append(watch.event(NOW + i, TID, "nudge_outcome", resolved=0, persisted=1))
            events.append(watch.event(NOW + i, TID, "outage"))
            events.append(watch.event(NOW + i, TID, "recovered", minutes=20))
        res = watch.summary(self.state, events, NOW + 10, days=7)
        self.assertEqual(res["stewards"][TID]["nudges"], 3)
        self.assertEqual(res["stewards"][TID]["resolve_share"], 0.0)
        self.assertEqual({h["hook"] for h in res["hooks"]}, {"nudge_ignored", "frequent_outage"})
        old = watch.summary(self.state, events, NOW + 8 * 86400, days=7)
        self.assertEqual(old["stewards"], {})

    def test_long_lived_child_is_listed_once_then_daily_until_it_leaves_the_line(self):
        child = "thr_child00001"
        self.workbook.write_text(GOOD.replace("← waiting on user", f"← in progress {child}"))
        self.bb.set(child, status="active", parent=TID, idle=0, created_at=NOW - 11 * HOUR)
        self.assertEqual(self.tick(NOW)["result"], "ok")
        self.assertEqual(self.bb.tells, [])
        self.assertEqual(self.tick(NOW + HOUR)["result"], "ok")
        self.assertEqual(len(self.bb.tells), 1)
        self.assertIn(f"{child} created 12 h ago", self.bb.tells[0][1])
        self.tick(NOW + 2 * HOUR)
        self.tick(NOW + 24 * HOUR)
        self.assertEqual(len(self.bb.tells), 1)
        self.tick(NOW + 25 * HOUR)
        self.assertEqual(len(self.bb.tells), 2)
        self.assertIn("long-lived child threads: thr_child00001 36 h", self.report(NOW + 25 * HOUR))
        counts = watch.summary(self.state, watch.read_events(self.state_path), NOW + 26 * HOUR, days=7)["stewards"][TID]
        self.assertEqual((counts["long_lived"], counts["long_lived_repeats"]), (2, 1))
        self.workbook.write_text(GOOD)
        self.tick(NOW + 26 * HOUR)
        self.assertNotIn("long_lived", self.state["stewards"][TID])
        self.assertEqual(len(self.bb.tells), 2)

    def test_long_lived_reminder_respects_dry_run_and_is_not_resent_after_failed_send(self):
        child = "thr_child00001"
        self.workbook.write_text(GOOD.replace("← waiting on user", f"← in progress {child}"))
        self.bb.set(child, status="active", idle=0, created_at=NOW - 20 * HOUR)
        self.tick(NOW, dry_run=True)
        self.assertEqual(self.bb.tells, [])
        self.assertFalse(self.state_path.exists())
        self.state["stewards"][TID].pop("long_lived", None)
        self.bb.fail_tell = True
        self.assertEqual(self.tick(NOW)["result"], "ok")
        self.bb.fail_tell = False
        self.tick(NOW + HOUR)
        self.assertEqual(self.bb.tells, [])
        self.assertIn("reminder failed to send", self.report(NOW + HOUR))

    def test_long_lived_reminder_survives_reregistration_and_its_failure_leaves_reconciliation_running(self):
        child = "thr_child00001"
        self.workbook.write_text(BROKEN.replace("← waiting on user", f"← in progress {child}"))
        self.bb.set(child, status="active", idle=0, created_at=NOW - 20 * HOUR)
        with mock.patch.object(watch.Checker, "check_long_lived", side_effect=RuntimeError("boom")):
            self.assertEqual(self.tick(NOW)["result"], "nudged")
        self.assertEqual(len(self.bb.tells), 1)
        self.assertEqual(self.bb.retries, [])
        self.assertIn("long_lived", [e.get("source") for e in watch.read_events(self.state_path)])
        reminders = lambda: [m for _, m in self.bb.tells if "lived long" in m]
        self.assertEqual(reminders(), [])
        self.tick(NOW + HOUR)
        self.assertEqual(len(reminders()), 1)
        watch.register(self.state, self.bb, TID, str(self.workbook), manage_automation=False, state_path=self.state_path)
        self.tick(NOW + 2 * HOUR)
        self.assertEqual(len(reminders()), 1)

    def test_thread_creation_time_is_read_in_seconds(self):
        self.assertEqual(watch.sw.normalize_thread({"id": "thr_x", "createdAt": NOW * 1000})["created_at"], NOW)

    def requested(self, model="fable", level="high"):
        self.bb.logs = [{"seq": 1, "type": "client/turn/requested",
                         "data": {"execution": {"model": model, "reasoningLevel": level}}}]

    def spawn(self, brief="brief", **kwargs):
        return watch.spawn_steward(self.state, self.bb, TID, "CI upkeep", brief, **{"project": "proj_x", **kwargs})

    def test_spawn_opens_a_peer_on_the_same_configuration_and_moves_named_children(self):
        self.bb.set(provider="claude-code")
        self.requested()
        res = self.spawn("User said: split it.\n", moves=["thr_child00001"])
        prompt, options = self.bb.spawned[0]
        self.assertEqual(prompt, '/bb-steward new goal "CI upkeep"\n\nUser said: split it.\n')
        self.assertEqual(options, {"provider": "claude-code", "model": "fable", "reasoning_level": "high",
                                   "permission_mode": "full", "project": "proj_x", "environment": None})
        self.assertEqual(self.bb.reparents, [("thr_child00001", "thr_spawned01")])
        self.assertEqual([t for t, _ in self.bb.tells], ["thr_child00001"])
        self.assertEqual((res["thread"], [s["ok"] for s in res["steps"]]), ("thr_spawned01", [True, True]))

    def test_spawn_move_steps_fail_independently(self):
        self.bb.set(provider="claude-code")
        self.requested()
        self.bb.reparent = mock.Mock(side_effect=watch.WatchError("move failed"))
        res = self.spawn(moves=["thr_child00001", "thr_child00002"])
        self.assertEqual([(s["step"], s["ok"]) for s in res["steps"]],
                         [("reparent:thr_child00001", False), ("notify:thr_child00001", True),
                          ("reparent:thr_child00002", False), ("notify:thr_child00002", True)])
        self.bb.reparent = mock.Mock()
        self.bb.fail_tell = True
        res = self.spawn(moves=["thr_child00001"])
        self.assertEqual([s["ok"] for s in res["steps"]], [True, False])
        self.assertEqual(res["thread"], "thr_spawned01")

    def test_spawn_successor_hands_over_this_workbook_and_user_choice_keeps_the_reasoning_level(self):
        self.bb.set(provider="claude-code")
        self.requested()
        self.spawn(successor=True, provider="codex", model="astra", environment="/data/code/other")
        prompt, options = self.bb.spawned[0]
        self.assertTrue(prompt.startswith(f'/bb-steward take over @thread:{TID}, goal "CI upkeep"'))
        self.assertIn(f"Workbook: {self.workbook}", prompt)
        self.assertEqual((options["provider"], options["model"], options["reasoning_level"], options["environment"]),
                         ("codex", "astra", "high", "/data/code/other"))
        self.spawn(model="astra", reasoning="low")
        self.assertEqual([self.bb.spawned[1][1][k] for k in ("provider", "model", "reasoning_level")],
                         ["claude-code", "astra", "low"])

    def test_spawn_states_the_gap_instead_of_falling_back_and_dry_run_creates_nothing(self):
        self.bb.set(provider="claude-code")
        gaps = ({}, {"model": "astra"}, {"brief": " "}, {"provider": "codex"}, {"project": None},
                {"successor": True, "moves": ["thr_child00001"]})
        for kwargs in gaps:
            with self.assertRaises(watch.WatchError, msg=kwargs):
                self.spawn(**kwargs)
        self.requested()
        del self.state["stewards"][TID]
        with self.assertRaises(watch.WatchError):
            self.spawn(successor=True)
        preview = self.spawn(dry_run=True)
        self.assertEqual((preview["model"], preview["permission_mode"]), ("fable", "full"))
        self.assertEqual(self.bb.spawned, [])

    def test_spawn_passes_the_project_and_reads_the_created_thread_from_bb(self):
        bb = watch.Bb()
        with mock.patch.object(watch.Bb, "_run", return_value={"id": "thr_real00001"}) as run:
            self.assertEqual(bb.spawn("hello", provider="p", model="m", reasoning_level=None,
                                      permission_mode="full", project="proj_x", environment=None), "thr_real00001")
        args = run.call_args.args[0]
        self.assertEqual(args, ["thread", "spawn", "--prompt-file", "-", "--provider", "p", "--model", "m",
                                "--permission-mode", "full", "--project", "proj_x"])
        self.assertEqual(run.call_args.kwargs["stdin"], "hello")
        with mock.patch.object(watch.Bb, "_run", return_value={}), self.assertRaises(watch.WatchError):
            bb.spawn("hello", project="proj_x")

    def quota_turn(self, **extra):
        self.bb.set(status="error", project="proj_example", provider="example", queued=True)
        self.bb.logs = [
            {"seq": 1, "type": "client/turn/requested",
             "data": {"requestId": "current", "execution": {"model": "example", "reasoningLevel": "high"}}},
            {"seq": 2, "type": "provider/error", "createdAt": NOW * 1000,
             "data": {"errorInfo": {"category": "rate-limit"}, **extra}},
            {"seq": 3, "type": "turn/completed", "data": {"status": "failed"}},
        ]

    def test_quota_unknown_reset_claim_survives_reload_and_dry_run(self):
        self.quota_turn()
        self.assertEqual(self.tick(NOW, True)["result"], "would_spawn")
        self.assertFalse(self.bb.spawned or self.state_path.exists())
        self.assertEqual(self.tick(NOW)["result"], "successor")
        self.state = watch.load_state(self.state_path)
        self.tick(NOW + HOUR)
        self.assertEqual(len(self.bb.spawned), 1)
        prompt, opts = self.bb.spawned[0]
        self.assertEqual(opts["project"], "proj_example")
        brief = json.loads(prompt.splitlines()[-1])
        self.assertEqual(brief["workbook"], str(self.workbook))
        self.assertEqual(brief["old"], TID)
        self.assertIn("backfill", brief["next"])
        self.assertFalse(self.bb.retries)
        self.assertIn("HANDOVER NEEDED", self.bb.titles[-1][1])

    def test_quota_distant_reset_and_stale_diagnostic(self):
        self.quota_turn(resetsAtMs=(NOW + HOUR) * 1000)
        self.bb.retry_diagnostic = lambda tid: {"requestId": "previous", "availability": {"kind": "ready"}}
        self.assertEqual(self.tick(NOW)["result"], "successor")

    def test_quota_near_reset_by_current_diagnostic(self):
        self.quota_turn()
        self.bb.retry_diagnostic = lambda tid: {"requestId": "current", "availability": {
            "kind": "blocked", "retryAt": (NOW + 60) * 1000}}
        self.tick(NOW)
        self.assertFalse(self.bb.spawned)

    def test_quota_near_reset_and_previous_turn_do_not_rotate(self):
        self.quota_turn(resetAt=NOW + 120)
        self.tick(NOW)
        self.bb.logs.extend([{"seq": 4, "type": "turn/started"},
                             {"seq": 5, "type": "provider/error", "data": {"message": "offline"}}])
        self.tick(NOW + HOUR)
        self.assertFalse(self.bb.spawned)

    def test_near_blocked_window_prevents_rotation(self):
        self.quota_turn()
        self.bb.logs.append({"seq": 4, "type": "provider/rateLimits/updated", "data": {
            "rateLimits": {"windows": [{"status": "blocked", "resetsAtMs": (NOW + 120) * 1000}]}}})
        self.tick(NOW)
        self.assertFalse(self.bb.spawned)

    def test_unclear_failure_alerts_without_spawning(self):
        self.bb.set(status="error", queued=True)
        self.tick(NOW)
        self.assertFalse(self.bb.spawned)
        self.assertIn("HANDOVER NEEDED", self.bb.titles[-1][1])
        self.assertIn("unknown_failure", self.report(NOW))

    def test_failed_spawn_marks_title_and_logs_once(self):
        self.quota_turn()
        self.bb.spawn = mock.Mock(side_effect=watch.WatchError("timeout"))
        self.tick(NOW)
        self.tick(NOW + HOUR)
        self.bb.spawn.assert_called_once()
        self.assertIn("HANDOVER NEEDED", self.bb.titles[-1][1])
        self.assertIn("timeout", self.report(NOW + HOUR))

    def test_project_automation_content_and_partial_failure(self):
        self.bb.set(project="proj_example")
        new = "thr_next"
        script = {"mode": "script", "script": f"echo {TID}", "env": {"TO": f"@thread:{TID}", "KEEP": "x"}}
        self.bb.automations = {
            "script": {"id": "script", "enabled": True, "execution": {"mode": "script", "scriptFile": "run"}},
            "agent": {"id": "agent", "enabled": True, "execution": {"prompt": f"{TID} {TID}_other"}},
            "off": {"id": "off", "enabled": False, "execution": script},
            "other": {"id": "other", "enabled": True, "execution": {"targetThreadId": "thr_else"}},
        }
        self.bb.automation_show = lambda aid, pid: {"execution": script}
        self.bb.update_automation_fields = mock.Mock(side_effect=[watch.WatchError("private"), None])
        result = watch.handover(self.bb, TID, new, self.state["stewards"][TID], NOW)
        calls = self.bb.update_automation_fields.call_args_list
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0].kwargs["script"], f"echo {new}")
        self.assertEqual(json.loads(calls[0].kwargs["env_json"]), {"TO": f"@thread:{new}", "KEEP": "x"})
        self.assertEqual(calls[1].kwargs, {"prompt": f"{new} {TID}_other"})
        self.assertFalse(self.bb.retargeted)
        steps = {s["automation"]: s for s in result["steps"] if "automation" in s}
        self.assertFalse(steps["script"]["ok"])
        self.assertIn("error", steps["script"])
        self.assertTrue(steps["agent"]["ok"])
        self.assertNotIn("private", json.dumps(result))

    def test_rules_report_only_and_roster_lookup_after_takeover(self):
        workbook = self.dir / ".local" / "steward" / "goal.md"
        workbook.parent.mkdir(parents=True)
        (workbook.parent / ".git").mkdir()
        workbook.write_text(GOOD)
        self.state["stewards"][TID]["workbook"] = str(workbook)
        for file in ("AGENTS.md", "rules.md", "team-rules.md"):
            (self.dir / file).write_text(f"heading\n{TID}")
        self.bb.set("thr_next", project="proj_example")
        res = watch.register(self.state, self.bb, "thr_next", workbook, state_path=self.state_path, manage_automation=False)
        matches = next(s["matches"] for s in res["handovers"][0]["steps"] if "matches" in s)
        self.assertEqual(len(matches), 3)
        for item in matches:
            self.assertEqual(item["line"], 2)
            self.assertIn(TID, Path(item["path"]).read_text())
        for query in ({"name": "A"}, {"workbook": workbook}):
            rows = watch.roster(self.state, self.bb, **query)["stewards"]
            self.assertEqual([r["thread"] for r in rows], ["thr_next"])

    def test_takeover_registration_skips_grilling_and_retargets_enabled_automations(self):
        own = watch.register(self.state, self.bb, TID, str(self.workbook), manage_automation=False, state_path=self.state_path)
        self.assertNotIn("next", own)
        self.bb.target_automations[TID] = [
            {"id": "auto_live1", "projectId": "proj_x", "enabled": True},
            {"id": "auto_dead1", "projectId": "proj_x", "enabled": False},
        ]
        self.bb.set("thr_new00001")
        taken = watch.register(self.state, self.bb, "thr_new00001", str(self.workbook), manage_automation=False,
                               state_path=self.state_path)
        self.assertNotIn("next", taken)
        self.assertEqual(self.bb.retargeted, [("auto_live1", "proj_x", "thr_new00001")])
        steps = {s["step"]: s["ok"] for s in taken["handovers"][0]["steps"]}
        self.assertTrue(steps["targeted_automations"])
        self.assertTrue(steps["retarget_automation:auto_live1"])
        self.assertNotIn("retarget_automation:auto_dead1", steps)


class CliTests(unittest.TestCase):
    def test_run_is_silent_when_nothing_to_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / "watch.json"
            state.write_text(json.dumps(watch.empty_state()))
            out = subprocess.run([sys.executable, str(SCRIPTS / "steward_watch.py"), "--state", str(state), "run"],
                                 capture_output=True, text=True)
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertEqual(out.stdout, "")

    def test_run_reports_storage_failure_without_failing_the_automation(self):
        with tempfile.TemporaryDirectory() as tmp:
            blocker = Path(tmp) / "not-a-dir"
            blocker.write_text("x")
            out = subprocess.run([sys.executable, str(SCRIPTS / "steward_watch.py"), "--state", str(blocker / "watch.json"), "run"],
                                 capture_output=True, text=True)
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertIn("Watchdog did not finish", out.stdout)


class PluginSyncTests(unittest.TestCase):
    def test_register_reads_actual_header_link_and_skips_unavailable_plugin(self):
        with tempfile.TemporaryDirectory() as temp:
            workbook = Path(temp) / "workbook.md"
            workbook.write_text("# Goal\n\n[Requirements ledger](different%20ledger.md)\n\n## Route\n")
            entry = {"workbook": str(workbook), "name": "Goal"}
            bb = FakeBb()
            self.assertEqual(watch.sync_plugin(bb, "register", TID, entry)["status"], "registered")
            self.assertEqual(bb.plugin_calls[0][1]["ledger"], str(Path(temp) / "different ledger.md"))
            with mock.patch.object(bb, "steward", side_effect=watch.WatchError("not installed")):
                self.assertEqual(watch.sync_plugin(bb, "register", TID, entry)["status"], "skipped")
            self.assertEqual(watch.sync_plugin(bb, "unregister", TID)["status"], "unregistered")

    def test_failed_unregister_survives_reload_and_retries_without_a_steward(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "watch.json"
            state = watch.empty_state()
            bb = FakeBb()
            watch.save_state(path, state)
            with mock.patch.object(bb, "steward", side_effect=watch.WatchError("unavailable")), mock.patch.object(watch, "Bb", return_value=bb), contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(watch.main(["--state", str(path), "unregister", "--thread", TID]), 0)
                self.assertEqual(json.loads(output.getvalue())["plugin"]["status"], "skipped")
            state = watch.load_state(path)
            self.assertEqual(state["pending_plugin_unregistrations"], [TID])
            watch.run(state, path, bb, now=NOW, dry_run=True)
            self.assertEqual(bb.plugin_calls, [])
            watch.run(state, path, bb, now=NOW)
            self.assertEqual(watch.load_state(path)["pending_plugin_unregistrations"], [])
            self.assertEqual(bb.plugin_calls, [("unregister", {"thread": TID})])

    def test_pending_cleanup_rotates_failures_instead_of_starving_later_threads(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "watch.json"
            state = watch.empty_state()
            blocked = [f"blocked-{i:02d}" for i in range(20)]
            state["pending_plugin_unregistrations"] = [*blocked, "ready"]
            bb = FakeBb()
            real_steward = bb.steward
            def steward(command, **values):
                if values["thread"] in blocked:
                    raise watch.WatchError("unavailable")
                return real_steward(command, **values)
            bb.steward = steward
            watch.run(state, path, bb, now=NOW)
            watch.run(state, path, bb, now=NOW)
            self.assertEqual(bb.plugin_calls, [("unregister", {"thread": "ready"})])
            self.assertNotIn("ready", state["pending_plugin_unregistrations"])

    def test_git_ref_reregistration_and_reload_keep_source_binding_and_cancel_pending_cleanup(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp) / 'repo'
            subprocess.run(['git', 'init', '-q', str(repo)], check=True)
            git = ['git', '-C', str(repo)]
            subprocess.run(git + ['config', 'user.name', 'Test'], check=True)
            subprocess.run(git + ['config', 'user.email', 'test@example.invalid'], check=True)
            workbook = repo / 'workbook.md'
            workbook.write_text(GOOD.replace('Updated: 2026-10-26', '[Requirements ledger (history log)](history.md)'))
            (repo / 'history.md').write_text('# History log')
            subprocess.run(git + ['add', '.'], check=True)
            subprocess.run(git + ['commit', '-qm', 'initial'], check=True)
            subprocess.run(git + ['branch', '-M', 'main'], check=True)
            subprocess.run(git + ['remote', 'add', 'origin', str(repo)], check=True)
            path = Path(temp) / 'watch.json'
            state = watch.empty_state()
            state['pending_plugin_unregistrations'] = [TID]
            bb = FakeBb()
            result = watch.register(state, bb, TID, str(workbook), ref='origin/main', state_path=path, manage_automation=False)
            self.assertEqual(result['plugin']['status'], 'registered')
            watch.save_state(path, state)
            state = watch.load_state(path)
            watch.retry_plugin_unregistrations(state, bb, path)
            result = watch.register(state, bb, TID, str(workbook), state_path=path, manage_automation=False)
            self.assertEqual(result['ref'], 'origin/main')
            self.assertEqual([cmd for cmd, _ in bb.plugin_calls], ['register', 'register'])
            self.assertEqual(bb.plugin_calls[-1][1]['workbook'], 'workbook.md')
            self.assertEqual(bb.plugin_calls[-1][1]['repo'], str(repo))
            self.assertEqual(bb.plugin_calls[-1][1]['ledger_kind'], 'history')
            self.assertEqual(state['pending_plugin_unregistrations'], [])
            other = watch.register(state, bb, 'other', str(workbook), state_path=path, manage_automation=False)
            self.assertEqual(other['handovers'], [])
            self.assertIn(TID, state['stewards'])


if __name__ == "__main__":
    unittest.main()
