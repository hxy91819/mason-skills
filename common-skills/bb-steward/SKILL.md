---
name: bb-steward
description: Use $bb-steward to drive a confirmed plan across sessions, coordinate dependencies and hand off unresolved design or scope issues.
disable-model-invocation: true
triggers:
  - user
---

# BB Steward

## Before sending work to a child

This rule governs every dispatch, retry, follow-up and workbook update below. Track discussion and
execution separately for each matter. Independent confirmed work continues.

**Discussion is the default.** Questions, frustration, preferences, proposed solutions and corrections
to your understanding stay here. Let the user finish a series of messages. Answer from available evidence,
explain the trade-offs and recommend a concrete plan. Wait for the user to choose. While discussing it:

- Send no messages about it to new or existing threads, including research, documentation, scope changes
  and requests to pause. If you already dispatched prematurely, report what happened and propose how to
  handle work in flight. Wait for direction before contacting those threads again.
- Keep proposals out of Key decisions, executable Route entries and implementation requirements. If
  discussion needs a record, label it as open in the issue. A child's output or your own earlier entry
  cannot establish user approval.

**Execution starts** when the user directs a concrete action, accepts a specific plan or has already
authorized that action by a standing rule. Match each action to the target and outcome covered by that
decision. In a mixed message execute only the settled part. Use the original instruction if records
conflict. Write the brief yourself and proceed without asking again about the plan or wording.

- “Could we handle rare cases with a script?” leaves the solution open. Explaining how the script would
  work still leaves it open. “Add this case to the manual” authorizes that edit alone.
- Standing permission to investigate incidents and recover by the manual remains active. Designing a new
  recovery procedure or building a tool requires its own decision. Apply the same distinction to docs.
- Choose details that preserve agreed behavior and acceptance criteria. Deduplicating alerts leaves the
  trigger threshold intact. Return any proposed change of behavior, target, scope or trade-off to discussion.
  Use “Issue handoff” for complex choices.
- Routine progress needs no reply. Record durable facts in the workbook and requirement ledger. Contact
  the child only when it needs something to proceed, such as a confirmed change, a dependency update
  or a correction to meet agreed criteria. Combine related updates into one message.

## Execution

Drive the confirmed plan through dispatch, verification and delivery.
Reuse the project plan or tracker. If the route cannot show all dependencies and there is no existing list,
use the [local task template](references/execution.md) beside the workbook.
For each unfinished task track its owner, prerequisites, expected output and acceptance condition. On intake,
takeover and every result or blocker, check all affected downstream tasks. Dispatch ready independent work,
coordinate shared resources and get support for stalled work. Keep the workbook at stage level.

The steward owns decomposition, coordination, troubleshooting and acceptance. Check readily available facts
directly. During execution, when an authorized task needs heavy reading or
investigation — reading code and docs, digging through server logs for bug clues, gathering public sentiment and
external information — dispatch a read-only research thread: give it only the question, without the steward's
guesses; have it return facts and possible causes with evidence; it does not decide what to do and changes nothing.
Bugs the user reports go to a fix thread only once the user confirms this is a bug to be fixed, not a passing
remark in discussion: the task brief carries the user's exact words, attachment paths and the plainly visible
symptom; root-cause localization is the fix thread's job. Code and doc changes, long-running work and work that
handles secrets are also dispatched. A child thread's summary drops detail, and
its errors read just as confidently as its correct conclusions, so judgment is never outsourced and acceptance
never relies on the summary alone. Only arrange an independent code review when the user explicitly requests one. Verify acceptance against the agreed goal and evidence even when a review report is available.

Before starting, load `$bb-model-routing`; dispatching, difficulty classification, task briefs and waiting
rules all follow it.

After context compaction this skill's body is no longer in context; the summary keeps only a paraphrase and loses a
bit more with each compaction: one steward, after 16 compactions, had no requirement ledger left in its summary and
recorded nothing for the next three days. After every compaction, before continuing work, re-read this SKILL.md and
the "Judgment and invocation" section of `$bb-model-routing`, then recover active state per “Session start”
and record any user requirements not yet entered.

When the user chooses Story decomposition and unattended continuous execution, hand planning to a separate
`$large-task-planning` session. Once the user confirms the plan, switch to `$large-task-orchestrator`: the workbook's route goes into
the SPEC delivery route, key decisions into the SPEC settled trade-offs, user to-dos into STATUS needs-attention;
then delete the workbook. The two systems never coexist.

## One steward, one goal

A steward is responsible only for the goal in the workbook title. Stuffing in work outside that goal makes the route
and decisions messier, fills context faster, compacts more often, and loses the rules faster. The goal can be a
finite piece of work or a standing area the user has marked out (such as day-to-day maintenance of one environment);
an area is never finished, so stewards are rotated via the watchdog's compaction reminders.

- Take a confirmed user request that serves the goal or takes one or two dispatches without adding a route
  stage. A discovery by a worker does not expand the goal, even when the fix looks small.
- A new request would add a route stage and does not serve the title goal: record it in the requirement ledger
  first, and suggest in your reply handing it to a new steward; when the user agrees or asks directly, split it off
  as below. If the user explicitly wants this steward to take it, take it.
- Title goal complete: close out every route line, reconcile the requirement ledger, release the watchdog per
  "Retirement and steward collaboration", then tell the user this steward can be archived and later goals get a new
  steward. The workbook title stays unchanged with the goal.

Splitting work to a new steward is done by this steward, writing the hand-off while it still knows the backstory:

1. Open the new steward with the script, passing the brief on stdin:

   ```bash
   python3 scripts/steward_watch.py spawn --goal '<goal>' [--move <child thread> ...] <<'EOF'
   <brief>
   EOF
   ```

   It opens a thread in the current project without a parent (the new steward answers directly to the user) on
   this steward's provider, model and reasoning level with full access, sends `/bb-steward new goal "<goal>"`
   followed by the brief, moves each `--move` child thread over and tells it who is now responsible. Pass
   `--provider`, `--model`, `--reasoning-level`, `--project` or `--environment` only when the user names another
   configuration or directory. When it cannot read this steward's configuration it stops and names the missing
   value: tell the user the gap and the alternatives. `--dry-run` previews. Worker child threads still go through
   `$bb-model-routing`; any other direct `bb thread spawn` passes `--permission-mode full` explicitly, since an
   omitted mode falls back to the project's remembered one and `auto` is forbidden.
   The brief states: the user's exact words on this matter with dates, existing child threads with their status
   and output locations, background material paths, resources shared with this steward and how to coordinate
   (e.g. whom to ask for a test-environment window), off-limits scope, related decisions the user has already
   made, and the next step. Note that this steward's workbook is read-only reference, and the new steward creates
   its own workbook and requirement ledger.
2. If a step in the command's output `steps` failed, complete that move or notice by hand
   (`bb thread update <thread> --parent-thread <new steward>`, `bb thread tell`).
3. User to-dos belonging to the new goal are handed to the new steward and renumbered there; in this workbook mark
   the original items completed and note which number they moved to, so one matter has only one number. Conventions
   that apply to both sides move into `shared-conventions.md` (see key decisions under "Workbook").
4. Remove those lines from this workbook's route, record one key-decision line
   "<item> split to thr_new (date, user request)"; mark the matching requirement-ledger rows `Superseded` pointing to the
   new steward.

After that, ask the user to send messages about this matter directly to the new steward; anything sent to this
steward is forwarded to the new one.

## Workbook

One per goal, managed offline on this machine, default path `.local/steward/<topic>.md`; if the project `AGENTS.md`
specifies otherwise, the project wins. The workbook root sits under the main checkout root (the parent directory of
`git rev-parse --git-common-dir`), shared by all worktrees. The steward maintains the workbook, requirement ledger, local task list and issue briefs directly,
committing only to the local git in that directory: no remote, no push, no MR, and never into the
project repository or the project's doc index. The steward also maintains the routing line in the project
`AGENTS.md` directly and commits it per project conventions; all other changes are dispatched. Child threads read
the workbook only via "Read first". Format: see the [workbook template](references/workbook-template.md). For old
projects whose workbook still lives on a remote branch of the project repository, or that keep a historical running
log, also read [legacy sources](references/legacy-sources.md).

The workbook has exactly three sections, each with its own admission criteria. The section headings are the literal
`## Route`, `## Key decisions` and `## User to-dos`, in that order; the scripts parse them. Workbooks and ledgers
written with the earlier Chinese vocabulary stay valid and keep their language; the scripts never translate them.

- **Route**: one line per active stage, including confirmed work open across turns. End unfinished lines with
  a `←` status from “Closing reconciliation”. Link the task list or roadmap and show current independent branches
  and waits. Keep detailed dependencies in the linked list. Task lists, "what was done", sub-task
  matrices, live quota counts and intermediate commit SHAs belong in project issues, dispatch text and git log.
  Completed lines state the result: remaining parts within authorized scope are split into new lines and carried on;
  things only the user can decide go into user to-dos; a "pending user decision" written only inside a completed line
  is followed up by no one and silently gets dropped.
- **Key decisions**: record only when both hold: the next session would likely redo or reverse the work
  without knowing it, and it cannot be derived from code, git or existing docs. One line each: decision, date,
  reason, scope of impact. When a new decision overrides or narrows an old one, rewrite the old line in place so one line holds the current rule; when a user decision supersedes plan docs or handoffs, mark them superseded in the same turn. When the
  project already has a decision registry (decision map, ADR), keep only the link; what remains here is usually just
  operating conventions between steward and user, e.g. which matters the user rules on personally, which review is
  always dispatched before merging. Apply this retention test to accepted decisions only. Keep only entries that still constrain unfinished work or daily operation:
  move out entries whose affected stages are all complete or that have been written into project docs/ADRs (the
  requirement ledger keeps the original words and outcome); exceeding the suggested count is only a reminder, and
  user decisions that still bind stay. When one project has several stewards, conventions that apply to all of them
  (e.g. how to report spend, who may merge) live only in `shared-conventions.md` in the workbook directory, and each
  workbook holds one link line here; when the user changes one of them, the steward that heard it edits that file and
  `bb thread tell`s the other stewards.
- **User to-dos**: only things the user personally must do. Each has a fixed number (D1, D2…; new numbers
  increase, existing ones never change), so the user can reply "D3 approved". When one project has several
  stewards, numbers carry this steward's short prefix (e.g. `HST-D3`, `CI-D3`) so the user does not approve the wrong
  thing in the wrong thread. Each item states what to do, background (what it is, why the user must do it now, what
  happens if not; explain codenames the user doesn't know), recommendation, why only the user can do it, which stage
  it blocks, date raised, status. "Why only the user can do it" starts with a category, written
  `<category>: <detail>`, one of `direction` (what to build or cut, and product or architecture trade-offs between
  approaches), `credentials`, `physical device` (including offline sessions), `external communication`,
  `irreversible launch`, `user reserved` (only matters the user explicitly asked to rule on personally — never a
  catch-all for routine execution choices); anything else is driven by the steward, see “Issue handoff”.
  For items blocking no stage,
  the "blocks" column says `not blocking`. Status is only `open` or `done`; when the user says it's done or the
  steward verifies it, change it to `done`. Keep the row through its first commit.

The workbook is a human-readable status page, not a run log: update it only on stage completion, route changes
(including the status after `←`, scheduled times, or dependency targets), key-decision changes or user-to-do status
changes; interim progress and quota counts stay out. After each edit, run the validation gate (three fixed section
headings, at most 180 visible characters per line, no tables in the route; more than 45 non-empty lines only
warns), and commit once it passes:

```bash
python3 scripts/steward_workbook.py --mode verify --compact --file <workbook path>
```

`verify` formats, validates structure, validates the ledger linked from the header, and runs static reconciliation,
in that order, stopping at the first failure. Use `--ledger` to point at an alternate ledger, `--dry-run` for a
read-only trial run. By default it prints one line with pass/fail, problem count and the failed step; exit code 0
means pass, 2 means fail. Add `--json` for per-step details, and `--verbose-warnings` as well when you need each
historical timestamp warning.

`format` records completion times automatically in `Asia/Singapore` (SGT) and sorts the route and user to-dos in
reverse chronological order: completed items by completion time, unfinished by time raised, ties keep original
order; no grouping by status or blocking. The steward only edits content and status; it never types the current
time or sorts by hand. The route's first-recorded time lives in an HTML comment and the completion time shows at the
line end; the to-do table gets `Raised` and `Done` columns added automatically, numbers unchanged.
Times are the moment the script first observed the change; completion transitions are detected relative to HEAD of
the Git repository containing the file, so commit after each format as usual; rerunning never refreshes existing
times. Old to-dos keep their raised dates; old route lines without dates use their first-recorded time. Historical
items already complete at first adoption and lacking a completion time are marked `unverified` and sorted
last, rather than passing today off as the historical completion date; verifiable times may be filled in from
records. A Git-ref workbook is run on the actual edited file on its branch, then committed and pushed per project
process; read-only remote snapshots are never written.

After successful reconciliation `--compact` keeps the three most recent completed stages and three most recent
closed to-dos, plus the highest ID per prefix. Only older rows already present verbatim in local Git HEAD can
leave the page. New or edited results must be committed first. Preserve the ledger and look up older details
with `git log -p -- <workbook>` in its repository. On a size warning review stale decisions and move detail to
the linked task list or issues. Keep all open stages, dependencies and binding decisions even above 45 lines.

## Requirement ledger

Each goal also gets `.local/steward/<topic>-requirements.md`, linked from the workbook header in one sentence; no line
limit. Format and examples: see the [workbook template](references/workbook-template.md). The workbook's three
sections answer where to go next, which trade-offs to remember, and what only the user can do; the requirement
ledger answers each requirement's status, result and material.

Apply “Before sending work to a child” first. Log what the user requested, including research, implementation, operating conventions, additions
and corrections; one message containing several independent requests becomes several rows. Each requirement gets a
row with status `In progress` in the same turn it is received; when the status changes, update in place and keep the old
rows. When taking over an existing goal, backfill historical requirements from readable context, deliverables and
existing records; for results that cannot be verified, state the gap rather than guessing completion.

Sections by period (`## <start date> onward (<topic>)`), each with one table
`| Date | Requirement | Status | Result | Material |`. Status uses only these seven values:

| Status | Meaning and what the result must say |
| --- | --- |
| Done | The requested deliverable is accepted; result states actual output and effect |
| Adopted | The suggestion or convention is accepted and written into the relevant rules; state where |
| Partially adopted | State what was and wasn't accepted, and where the remainder went |
| In progress | Being driven; state current progress or dependency |
| Awaiting user | Next step needs user action or a ruling; state the concrete question, matching a workbook user to-do |
| Superseded | A later requirement replaced this one; result states which row or matter replaced it |
| Excluded | No longer pursued; result states why |

Material for Done/Adopted must be a locatable link, file path, commit, PR, or the explicit literal `session reply`
(a date may be attached). Results state quantifiable conclusions, e.g. "CI 21→8 min (-62%)"; when not
quantifiable, state the concrete change and scope, never just "done" in place of a result. Material links should
open directly; local material notes its applicable scope, temporary previews note their expiry; the script only
checks the material's form and does not prove it is reachable or the conclusion true.

Before reporting pending decisions, reconcile `Awaiting user` and research recommendations against issue ownership
and current dependencies. Only genuine outstanding user actions belong in to-dos. Discovered issues alone are
not user requests.

Validate and commit after every ledger update:

```bash
python3 scripts/steward_workbook.py --mode ledger-check --file <ledger path>
```

`ledger-check` prints a one-line summary by default; exit code 0 means pass, 2 means fail. Add `--json` for the full
errors and statistics.

## Session start

1. If there is no workbook, run `python3 scripts/steward_workbook.py --mode init [--repo <project path>]`, handle its
   output prompts, then create the workbook and ledger from the template. When creating a new workbook, recover the
   route position and already-buried user to-dos from the child threads in `bb status`, the current session context,
   git log and existing project plans.
2. Read the workbook, active task dependencies, [active issue summaries](references/execution.md) and open
   ledger rows. Search historical rows by topic or ID
   only as needed. If the linked ledger is missing, create and link it. Read
   `bb status`, check the branch, `git status --short`, and `git worktree list`.
3. First check your own status per "Retirement and steward collaboration": a retired thread that receives a late
   notification stays retired, and re-registers only when the user explicitly resumes that goal. Otherwise register
   the watchdog (see "Watchdog"); a non-empty `handovers` in its output means you have taken over another thread —
   complete it per "Takeover".
4. Recover the confirmed goal, scope, acceptance criteria and next actions from the handoff and records. Start
   ready work without re-confirmation. Keep unresolved proposals in discussion across handoffs and compaction.

## Takeover

After a session fault or model downgrade, the steward may hand over to a same-model successor. Context compaction
only prompts the steward to reload its operating material. The steward or user decides manually whether to open a new
thread:

- Update and commit the workbook, ledger and any local task and issue changes. Link the active task source from
  the route so a successor can recover dependencies without reading the transcript.
- Check timing: if an active release/cutover window is running or external countdown scripts hardcode this thread ID
  in their script/env, schedule the rotation on the route right after that window closes (`← after <window>`) and update
  any custom script IDs when rotating; otherwise run `python3 scripts/steward_watch.py spawn --goal '<goal>' --successor`
  (no `--move`) immediately, passing a brief of transient context not yet in the books, and leave a one-line pointer to
  `@thread:<new steward>` in this thread.

`spawn --successor` sends `/bb-steward take over @thread:<old steward>` with the workbook path and brief. Registering
the watchdog transfers every unarchived child and notifies only those still working (a notice would wake idle ones), updates enabled automation targets and project
prompt, script and environment references, cancels pending retries and tells the old steward to stop dispatching.
Check each `handovers[].steps[]` result. Complete failed steps manually and review `rule_thread_references`
matches by file and line. Registration leaves rule files unchanged.

Recover active state per “Session start”. Backfill missing requests without reopening dismissed issues:

- When `handovers` contains `ledger_gap`, the old steward received `messages` user messages from `since` onward
  while the ledger was not updated (`capped` true means there were actually more). Read user messages with
  `bb thread history <old thread> --json --limit 100` (newest first, `createdAt` is a millisecond timestamp), reading
  back until before `since`, increasing `--limit` if needed; skip script messages starting with `[bb`, record the
  rest one by one per "Requirement ledger", state the gap for results you cannot find, and add still-open items to
  the route.
- If the `ledger_gap` step failed, the gap is unknown; likewise read from the time of the ledger's last commit, per
  the item above.
- Without `ledger_gap`, read `bb thread log <old thread> --limit 3` and add any requirements the user raised that
  are not yet recorded.

Update one key-decision line in place: `Steward: thr_new (took over thr_old on MM-DD)`, and commit per
"Workbook".

Receiving a `[bb-steward handover]` instruction to stop dispatching means you have been taken over: stop dispatching and editing the workbook, point the
user to the new thread if they come to you, no reply needed.

## Retirement and steward collaboration

The script's roster distinguishes serving from retired; BB's `idle` only means the current turn is idle. Query it at
session start, before contacting another steward, or on receiving a notification from an old line:

```bash
python3 scripts/steward_watch.py roster
python3 scripts/steward_watch.py roster --thread <target thread>
python3 scripts/steward_watch.py roster --workbook <path> --json
python3 scripts/steward_watch.py roster --name <short name> --json
```

Write project delegations as “the serving steward of <workbook>, according to roster”. Omit thread IDs.
Workbook and name queries return serving stewards only. Resolve duplicate names by workbook.

The roster is shared on the same host and the same state file (`--state` / `BB_STEWARD_WATCH_STATE`), covering
stewards across projects; it is not a cross-machine directory. Output includes goal, workbook and live run state.
`serving` means in office; `retired` keeps the reason and an optional `successor`; `unavailable` means archived or
deleted, awaiting the next cleanup; `unknown` means the roster has no registered fact, so you cannot conclude
retirement from it.

With existing collaboration authorization, check the recipient's latest status before messaging: if serving,
contact it; if retired with a successor, follow `successor` until you reach a serving steward; if there is no
successor or it is unavailable, keep the dependency in your own route, state that no one has picked it up, and stop
chasing the old thread. For unknown status, first check the thread's and workbook's ownership records. Notify only
affected serving stewards of shared-convention changes; finding them on the roster does not mean broadcasting.
Stewards whose skill body is still in context also re-query before the next contact.

When the goal is complete or the user explicitly ends this line, the steward retires on its own, without asking the
user to approve a release check:

```bash
python3 scripts/steward_watch.py retire --reason 'goal closed out'
# when there is a registered successor:
python3 scripts/steward_watch.py retire --reason 'handed over' --successor <new steward thread>
```

It defaults to the current `BB_THREAD_ID`; `--thread` can be passed explicitly. The command releases this thread's
watchdog and platform binding, cancels queued retries, and keeps the retirement destination; it does not archive the
thread, delete the workbook, broadcast notifications, or affect other stewards' checks. When output `plugin` or
`retry` is `skipped`, report the unfinished cleanup; a failed plugin unbind is retried by the next watchdog run.
When the output carries `cleanup` (routing lines in the project `AGENTS.md`, the evidence directory), follow its
`next` in the same turn.
`unregister` is the compatible release entry and also keeps the retirement record.
Waiting for the user, a scheduled window or child-thread reports still counts as serving; never retire merely because
idle. Automatic takeover also records the old steward's new destination.

When a retired thread receives a late message, first check its own destination: if there is a serving successor,
tell the sender that destination; otherwise say this line has ended. Stay retired; do not re-register or resume
dispatching because of a notification. When the user explicitly resumes the original goal, register per "Session
start"; registration clears this thread's old retired state.

## Issue handoff

Apply “Before sending work to a child” to fixes and requests for support. For a real blocker,
new out-of-scope dependency or complex design choice, investigate enough to hand off. Keep read-only
investigation tied to the confirmed task. Quantify impact where possible and identify unknowns. Report known
blockers immediately while evidence collection continues. Skip irrelevant findings. For relevant ones, follow
[issue tracking and ownership](references/execution.md) to record or update one issue linked to affected tasks.

For complex choices that need a separate discussion, give the user a link and a brief they can paste into a fresh session. Include the issue ID,
confirmed goal and boundaries, observed gap, evidence links and attempts, affected tasks and downstream impact,
what can continue, who can help, the exact question and the condition for resuming. Ask that session to return
the ID, user-confirmed decision, scope, constraints and acceptance criteria. Leave design exploration there.

- **Nonblocking** means the agreed outcome can still be delivered. Record the issue, surface it briefly and
  continue. Keep optional work outside the route until adopted. No approval or user to-do just for filing it.
- **Blocking** means a confirmed task cannot proceed or pass acceptance. Flag it immediately, name the affected
  branch and request the needed support. For execution support, contact the authorized owner or dispatch help
  and track the dependency. For a design or scope ruling owned by the user, ask for the decision here or use
  the separate discussion brief for complex choices. Link the issue in a `direction` to-do, recommend the next action
  and mark the directly blocked stage `waiting on user`. Track downstream stages with `after`. Human-only actions
  such as credentials use their own to-do category and need no design session. Continue all independent work and
  handle notifications without a synchronous question tool. Reassess impact as dependencies change.
- **Ownership**: when transferred, dismissed or unrelated, remove user waits and reminders for that issue.
  Track only the remaining delivery dependency. Never infer that acceptance passed or reopen a dismissed issue
  because a task still fails. An optional issue does not prevent retirement.
- **Return**: distinguish proposals from user decisions. Apply a confirmed decision once, update the same issue,
  ledger and affected tasks, close the decision to-do and dispatch newly ready work. Check every prerequisite
  before resuming each dependent. Close the issue when its resolution is verified or the user declines it.
  Filing an issue alone never completes a blocked requirement.

## Progress loop

1. For authorized work, search the ledger and route by topic keywords for similar requirements. Answer already-done
   ones with existing evidence; continue half-done ones under the original requirement row and stage rather than
   opening a new number and redoing from scratch. Then verify the facts that determine task scope (ownership, live
   or environment reality, the user's original intent); the task states verified facts, not speculation; if verifying
   requires heavy reading, dispatch a read-only research thread first. When relaying work, carry forward the
   original scope, decisions and acceptance criteria with the exact identifiers that distinguish this task from
   adjacent work. Link the source for details. For follow-ups in the same thread, identify the task and send the
   change. Leave implementation, line-by-line inspection and large data pulls to the child.
   Use `$bb-model-routing` for task briefs and difficulty tiers.
   Include the read-only workbook path under "Read first".
2. On a completion notification or a blocked-needs-ruling notification, read only the notification summary, the
   child thread's final reply and its git changes, not the whole child transcript; a strong-model session keeps its
   context for judgment, not for child outputs. When the result is something the user will touch directly
   (environment, configuration, cloud resources, external entry points), verify reality once with read-only commands
   before accepting and reporting. After a child thread completes, update the matching requirement row's status,
   concrete result and material; unaccepted parts stay `In progress`.
3. Check child decisions against the confirmed plan before acceptance. Return deviations for rework.
   Record durable implementation choices under Key decisions. If a proposal changes scope, design
   trade-offs or acceptance criteria, present the choice and your recommendation to the user. Keep it pending
   until the user decides, even if the child already implemented it. Continue independent work.
4. Before redispatching a failed task, reconcile the original brief with subsequent instructions and confirmed
   workbook decisions. Follow `$bb-model-routing` to send any revised brief in the first turn.

Five pacing constraints, the first three learned from a first production build that went through more than ten
overnight rounds of "write list — review — CI — approval — receipt":
- **List gaps before starting**: for provisioning, migration or first-build stages, have the child thread deliver a
  gap list first (item by item against the existing environment: configuration, credentials, accounts, permissions,
  network, migration, monitoring, each with owner and landing batch), then push forward in batches by the list.
  Discovering one step at a time costs a full extra round per gap.
- **Approve only high risk**: the steward approves only permission changes, deletions and irreversible operations,
  spend beyond pay-as-you-go scope, and operations touching others' resources or account-level settings; everything
  else the child thread executes directly from a merged, CI-passed exact list, with receipts merged alongside the
  next batch.
- **Dispatch long tasks quietly**: child threads that run in batches or wait for CI or review are dispatched with
  `--parent-notifications stuck`, so progress doesn't wake the steward every turn; stalls are caught by closing
  reconciliation and the watchdog.
- **One line per deliverable**: a task is the unit of work, sized for one child thread; an MR is the unit of
  delivery. One line (one branch, one MR) carries what the user would name as one thing; split it further only
  where parts go live at different times or need different approvers, or to keep production configuration apart
  from code. Dependent tasks commit to the line in sequence; smoke test and merge happen once per line,
  and a line merges as soon as its tasks are done; then remove its worktree and branch. When someone outside
  must approve the change, size it the way they ask. Every extra MR costs a CI round, a worktree on disk and one
  more state to carry across compactions: a project landing about a hundred MRs a day ended with thousands of
  leftover branches nobody could reconcile.
- **Fresh thread for the next task**: a session that keeps working piles up superseded instructions and abandoned
  approaches, and they steer what it does next: one acceptance thread, woken every 10 minutes for 20 hours,
  stalled at 30 of 56 cases behind waits it could have cleared itself, while a fresh thread settled a sibling
  problem in one round. Once a thread has delivered its task, the next task normally goes to a new thread, on the
  same line too; fixes, small follow-ups and any user-requested review stay with it. Dispatch new requirements only within confirmed scope. "It already has all the context" means the knowledge lives only
  in that session. When replacing such a thread, or when a line closes, ask the thread for knowledge candidates:
  each states what later work would need and which existing repository document it corrects. Rule on each by the
  admission test of "Key decisions"; most end with the thread. The thread writes only the adopted ones into the
  repository, correcting or deleting stale text before adding new; run state (leases, build IDs, checkpoints)
  goes into a hand-off note in thread storage for its successor.

## Closing reconciliation

Every unfinished route line is in exactly one of the following states, written after the line's `←`. The leading
keywords are literals parsed by the script:

- `in progress thr_xxx`: a thread is working on it; the line names its thread ID.
- `waiting on user`: there is an open user to-do whose "blocks" column names this line's stage number (or its title
  when the line has no number).
- `scheduled MM-DD HH:MM <what>`: an action with a set time, such as an automation, reminder or window.
- `after <item>: <dependent output>`: it consumes a prior item's output, shares a write target or test
  environment, or is sequenced behind it to keep pace, merge queue and blast radius manageable; once the prior
  item completes, this line should move.

"Later", "on hold" and "long-term" are not states: only lines whose plan the user has settled are dispatched; the
rest are labeled as one of the above per reality; items the user explicitly said not to do yet are removed from the
route and recorded in key decisions.
The watchdog reconciles by these four states every 30 minutes and sends you the problem lines; to check yourself,
run:

```bash
python3 scripts/steward_workbook.py --mode reconcile --live --file <workbook path>
```

Reconcile MRs against the forge's own list of open MRs for the goal, not from memory or the workbook: every MR
opened ends merged or closed.

## Watchdog

`scripts/steward_watch.py` runs every 30 minutes as a BB script automation, without calling a model. Register at
session start; the first registration creates the automation in the current project; re-register after moving the
workbook file:

```bash
python3 scripts/steward_watch.py register --workbook <absolute workbook path> [--name <short name>]
```

Registration also syncs the platform steward entry (workbook and ledger) and adds the "🎩" mark to the thread title;
the steward maintains neither. The thread title is just "<short name> steward"; the goal lives in the workbook title.
When registration output `plugin.status` is `skipped`, the platform entry is unavailable, so include the workbook
path when replying to the user; when the entry is available, don't repeat the link in replies.

The watchdog does the following; throttling and escalation rules are in the script's `--help`:

- If a failed turn hits a distant or unknown quota reset, the watchdog runs the same succession flow as
  `spawn --successor`. Follow the JSON brief and backfill both books first. A `HANDOVER NEEDED` title means
  check `report` and `roster` for an uncertain failure, launch or registration before opening another thread.
- When another steward turn fails with no retry queued, it retries on the steward's behalf, and after recovery reminds it to
  check notifications missed during the failure.
- When the steward is idle and reconciliation fails, it sends the problem lines to the steward; when the user sent a
  batch of messages and the ledger has not been updated, it nudges under the same reconciliation rules.
- When the steward is idle and no descendant has worked for two hours, it lists unfinished Route rows only if
  at least one can move. `waiting on user`, a future `scheduled` time and any `after` chain behind those waits
  all count as waiting. The reminder stays silent while the unfinished rows and states match the last reminder.
  Adding or removing rows or changing their states starts a fresh two-hour window. When reminded, dispatch what the
  user has already decided and can move now, and check whether each remaining wait still holds. If an `after` row can
  only be unblocked by an external event and no BB child thread will report back, choose a time to recheck and change
  the row to
  `scheduled MM-DD HH:MM <re-check what>`. The existing
  `schedule_passed` reconciliation will flag it after that time. Leave BB child-thread waits unchanged because
  completion already notifies the steward.
- When the steward's model changes (the model or reasoning level BB requested, or the model Claude Code actually
  replied with), it reminds once.
- After every context compaction it nudges the steward to re-read the rules. A new steward is opened only when the
  steward or user manually chooses the `Takeover` flow.
- When a child thread on an `in progress` line was created 12 hours ago or more, it lists the thread to the
  steward once, then every 24 hours while it stays on the line; see "Fresh thread for the next task".

On a `[bb-steward watchdog]` message, do what it says (reconciliation problems per "Closing reconciliation"); no
reply to it is needed. Before escalating a repeated problem, check ownership and remove stale waits per “Issue handoff”. Report only
current delivery impact for transferred or dismissed issues. Report model changes and recovery after long
interruptions when requested. For a model change, offer to switch back or open a new thread to take over.

## Review

Review dispatch records with `bb thread list` and `bb-dispatch --history-summary`, and watchdog records with
`scripts/steward_watch.py report` and `summary`; the watchdog log drops its older half beyond 2 MB, with no long-term
rollup.
