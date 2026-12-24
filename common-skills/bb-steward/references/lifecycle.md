# Steward ownership and recovery

Run commands from the skill root. Use only the section for the event at hand.

## Ownership

Check the latest roster before contacting another steward, including on late notifications.
The roster covers the same host and state file (`--state` or `BB_STEWARD_WATCH_STATE`).
Project delegations refer to “the serving steward of <workbook>, according to roster”. Thread IDs can change.

```bash
python3 scripts/steward_watch.py roster --thread <target thread>
python3 scripts/steward_watch.py roster --workbook <path> --json
python3 scripts/steward_watch.py roster --name <short name> --json
```

Name and workbook queries show serving stewards only. Resolve duplicate names by workbook.
For authorized collaboration, contact only affected `serving` stewards. Follow a retired steward's
`successor` to the current owner. For `unknown`, check thread and workbook ownership first.
If the owner is `unavailable` or retired without a successor, retain the dependency on your route,
report that it has no owner and stop contacting the old thread.

If you are retired, direct late senders to the serving successor or tell them the line ended.
Stay retired until the user explicitly resumes the original goal. Then register per “Session start”.

## Split a goal

After the user agrees, pass the new steward a brief on stdin. Include dated user wording, decisions,
scope limits, worker status, outputs, background paths, shared resources and coordination contacts,
and the next step. The old workbook is read-only background. The new goal gets its own workbook and ledger.

```bash
python3 scripts/steward_watch.py spawn --goal '<goal>' [--move <child thread> ...] <<'BRIEF'
<brief>
BRIEF
```

This opens a peer with full access in the same project on the current provider, model and reasoning level.
Use `--dry-run` to preview. Override `--provider`, `--model`, `--reasoning-level`, `--project` or `--environment`
only as specified by the user. If configuration is missing, report the gap and alternatives.
Dispatch workers via `$bb-model-routing`. Any other direct `bb thread spawn` must specify `--permission-mode full`.

Check `steps`. Repair failed moves with `bb thread update <thread> --parent-thread <new steward>`
and failed notices with `bb thread tell`. Renumber transferred user to-dos at the destination and close
the originals with their new IDs. Move common rules to `shared-conventions.md`. Remove transferred stages,
record the split, destination, date and user request in Key decisions and mark the old ledger rows
`Superseded` with the new steward. Direct the user there and forward subsequent messages about that goal.

## Unattended Stories

When the user chooses Story decomposition and unattended continuous execution, hand planning to a separate
`$large-task-planning` session. After the user confirms the plan, switch to `$large-task-orchestrator`.
Transfer the route and decisions to SPEC delivery route and settled trade-offs, and user to-dos to
STATUS needs-attention. Then delete the workbook so only the new workflow remains active.

## Takeover and recovery

On model change, offer to switch back or hand over. After a long interruption check missed notifications
with `bb thread log --self`. Report changes and recovery when requested. For `HANDOVER NEEDED`, check
`python3 scripts/steward_watch.py report` and the roster for failures, uncertain launches or incomplete
registration before opening another thread.

**Outgoing steward.** A session fault or downgrade may warrant a same-model successor. For a manual
handover the steward or user decides. Commit the workbook, ledger, tasks and issues with active task links.
If a release or cutover is active or a countdown script depends on the thread ID, queue the change
`← after <window>: rotate steward` for just after the window and update custom IDs at rotation.
Otherwise proceed now. Pass transient context on stdin, omit `--move` and leave a pointer to
`@thread:<new steward>` in the old thread.

```bash
python3 scripts/steward_watch.py spawn --goal '<goal>' --successor <<'BRIEF'
<transient context>
BRIEF
```

**Incoming steward.** For automatic quota succession follow the JSON brief. Register, then backfill both books before dispatch.
After registration check every `handovers[].steps[]` result, complete failed steps manually and review
`rule_thread_references` by file and line. The script leaves rule files unchanged. Restore active state
as in “Session start”. Recover missing user requests without reopening dismissed issues.

- For `ledger_gap`, use `bb thread history <old thread> --json --limit 100`. Read newest first back past
  `since` (`createdAt` is milliseconds), increasing the limit as needed. A capped count is only a lower bound.
  Skip script messages starting with `[bb`. Log requests individually, identify unverifiable results and
  restore open work to the route.
- If the gap check failed, use the ledger's last commit time as the starting point for the same search.
- Without a gap, check `bb thread log <old thread> --limit 3` for missing requests.

Replace the Key decisions entry `Steward: thr_new (took over thr_old on MM-DD)` and validate and commit.
The outgoing steward stops on the handover notice without acknowledging it.

## Retirement

On goal completion or explicit termination, retire without asking for another approval.
Use the second form when there is a registered successor.

```bash
python3 scripts/steward_watch.py retire --reason 'goal closed out'
python3 scripts/steward_watch.py retire --reason 'handed over' --successor <new steward thread>
```

The default target is the current thread. If `cleanup` is present, follow the top-level `next` for routing lines or evidence in
the same turn. Report skipped plugin or retry cleanup. The watchdog retries failed unbinding.
Keep the workbook and thread. Tell the user the thread can be archived and later goals get a new steward.
