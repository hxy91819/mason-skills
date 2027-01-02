---
name: bb-steward
description: Use $bb-steward to drive a confirmed plan across sessions, coordinate dependencies and hand off unresolved design or scope issues.
disable-model-invocation: true
triggers:
  - user
---

# BB Steward

## Before sending work to a child

- **The steward** breaks down agreed work, schedules it by the user's priorities and dependencies,
  coordinates shared resources and verifies delivery. Parallelize independent work when useful.
  Serialize conflicting writes, test windows and merges.
- **Workers** choose implementation details within the agreed design, behavior and acceptance criteria.
- **The user** makes all other decisions left open by the confirmed plan, their instructions and standing
  rules, even when the choice looks low-risk. These include technology selection, added complexity or
  maintenance costs, scope, acceptance criteria and competing business priorities. Pause only the work
  that depends on the decision. See “Issue handoff”.

For example, schedule two jobs sharing a test pool yourself. If only one can meet its deadline and the
user has set no priority, explain the impact and ask which takes precedence.

**Discussion is the default.** Let the user finish. Treat questions, preferences, frustration, ideas and
corrections as discussion. Use available evidence and recommend a plan. Keep proposals in discussion or
an open issue, outside decisions, the route and worker briefs. Send no thread messages about them, even
for research, docs or pausing work. If you dispatched prematurely, report it, propose a response and
wait for direction before contacting those threads.

**Execution starts** with a concrete user instruction, accepted plan or applicable standing rule. Act on
the covered target and outcome without reconfirmation. In mixed messages execute only the settled part.
Resolve conflicts from the user's own words. Worker output and workbook entries cannot grant approval.
Permission to recover by a manual covers that procedure. Designing a new one or building a tool needs its own decision.

## Session start

Load `$bb-model-routing` for dispatch, difficulty, briefs and waiting. After compaction reread its
“Judgment and invocation” section and this file, restore state below and record missed requests.

1. Check `bb status`, `git status --short --branch`, `git worktree list` and `python3 scripts/steward_watch.py roster`.
   For a retired thread, late notice or contact with another steward, follow [ownership](references/lifecycle.md#ownership) first.
2. Read the workbook, active dependencies, [open issues](references/execution.md#issues) and open ledger rows.
   For Git-ref workbooks or historical logs use [legacy sources](references/legacy-sources.md), including
   registration flags. For a missing local workbook or ledger follow [setup](references/workbook-template.md).
3. At startup and after moving the workbook, run
   `python3 scripts/steward_watch.py register --workbook <absolute path> [--name <short name>]`.
   Resolve any `handovers` per “Takeover”.
4. Recover the confirmed goal, scope and criteria. Resume ready work and keep unresolved proposals open.

## Workbook

Coordinate the workbook's named deliverable or standing area. Keep confirmed requests serving it and
small requests taking one or two dispatches without a new stage. Worker discoveries never expand the goal.
For unrelated work needing a stage, log the request first and suggest a [split](references/lifecycle.md#split-a-goal).
Split only at the user's direction. Keep it here if requested. For user-chosen unattended Story execution,
follow the [planning handoff](references/lifecycle.md#unattended-stories).

Keep each goal's workbook, ledger, task list and issues in local Git under the main checkout's
`.local/steward/` unless the project specifies another path. Keep them out of project Git, indexes and
remotes. Maintain and commit the project `AGENTS.md` routing line directly. Dispatch other project edits.

Update only changed stages, binding decisions and user to-dos. Follow the [entry rules](references/workbook-template.md#workbook-entries)
and [verify and commit](references/workbook-template.md#saving-changes) every workbook edit.

## Requirement ledger

Record each distinct user request in the same turn, including research, conventions and corrections.
Search the ledger and route first. Cite existing results or resume the existing row. Start new rows
as `In progress`. Update results and evidence in place, preserving history. Backfill missing requests
from evidence and mark unknowns. Keep suggestions and worker discoveries separate from requests.
Use [ledger statuses and evidence](references/workbook-template.md#requirement-ledger-template), validate and commit every update.

## Takeover

For succession, nonempty `handovers`, `HANDOVER NEEDED` or a session fault, follow [takeover and recovery](references/lifecycle.md#takeover-and-recovery).
A `[bb-steward handover]` stop instruction ends your dispatches and workbook edits immediately. Redirect the
user to the successor. Compaction alone calls for reloading.

## Dispatch

Track owner, prerequisites, output and acceptance in the plan, tracker or route. Use a
[local task list](references/execution.md#local-task-template) only if none can show dependencies.
Check affected downstream tasks on intake, takeover, results and blockers. Start only work with all inputs ready.

Verify ownership, environment and intent. Give workers scope, settled decisions, criteria, distinguishing
identifiers, source links and the read-only workbook under “Read first”. Include this guidance in the brief.

> If a requirement is unclear, you can ask the parent thread for clarification. Report open decisions
> with evidence and a recommendation. Pause only the steps that depend on an answer and continue
> independent work.

Answer questions using the confirmed plan, the user's instructions and standing rules. Follow
“Issue handoff” for decisions that remain open.

Dispatch code, docs, long-running work and secrets handling. Check simple facts directly. Workers investigate
their tasks. For a requested bug fix send the user's exact words, attachment paths and symptom. For separate
research, give a read-only thread the question without guesses and ask for evidence. Only arrange an
independent code review when the user explicitly requests one.

## Thread continuity

Keep related tasks and fixes with their worker. Split for useful parallelism, isolation or demonstrated
context problems. Routine progress needs no reply. Combine necessary follow-ups and send only the task and change.
Before redispatch, reconcile the brief with later instructions and decisions. Send revisions in the first turn.
Use `--parent-notifications stuck` for batches and CI or review waits.

## Issue handoff

For blockers, new dependencies or open decisions, gather read-only evidence within scope and update
[one issue per relevant finding](references/execution.md#issues). Flag blockers promptly. Arrange authorized
execution support yourself. Surface optional work once and leave it outside the route until adopted.

Explain options, impact, unknowns and your recommendation. Challenge excessive complexity, including
whether to simplify or drop the work. Discuss here or with the user in the worker thread. For a requested
separate discussion, give the issue link, goal, evidence, options, affected work and resumption condition.

Link a blocking decision to a `direction` to-do. Use the appropriate category for other user actions.
Mark that stage `waiting on user`, downstream stages `after` and the requirement `Awaiting user`.
Continue independent work, then go idle. Revisit only on material impact change or user request.
Before reporting, clear obsolete waits on transferred or dismissed issues. Track remaining dependencies.
Apply decisions once from the user's message, including in worker threads. Sync records, close the to-do
and resume ready work. Close the issue on verified resolution or user refusal. Acceptance still needs evidence.

## Acceptance and delivery

Check the worker's notification, reply, Git changes and evidence against the plan and direct user instructions.
Verify user-facing environments, settings, resources and entry points once with read-only commands. Return clear
deviations for rework. Use “Issue handoff” even for an open choice already implemented. Record actual results.

Before provisioning, migration or first builds, have workers list configuration, credentials, accounts,
permissions, network, migration and monitoring gaps by owner and batch. Match production actions and targets
to existing authorization. Workers execute the merged, CI-passed list and include receipts with the next batch.

Use one branch and MR per deliverable. Split for separate releases, approvers or production configuration.
Commit dependent work in order, smoke test once and merge when accepted and authorized. Remove the worktree
and branch per project rules. On handoff or closure ask the worker what must survive. Keep binding decisions,
correct agreed docs within scope and leave leases, build IDs and checkpoints in thread storage for the successor.

## Closing reconciliation

Each open stage ends in `←` and one [route state](references/workbook-template.md#workbook-entries).
Dispatch ready work. Recheck waits. Schedule external dependencies without a reporting thread for a timed
recheck. Leave child waits to notifications. Check open MRs at the forge until each is merged or closed.
When the goal completes or the user ends it, reconcile the route and ledger and [retire](references/lifecycle.md#retirement).
Waiting counts as serving. Optional issues do not block retirement.

## Watchdog and review

Act on `[bb-steward watchdog]` instructions without replying. Check issue ownership before escalation.
For model changes or interrupted sessions use [recovery](references/lifecycle.md#takeover-and-recovery).
Review dispatches via `bb thread list` and `bb-dispatch --history-summary`. Run `python3 scripts/steward_watch.py`
with `report` or `summary` for watchdog history. It drops the older half above 2 MB without a long-term rollup.
