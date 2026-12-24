# Workbook template

Run commands from the skill root. For a new goal, run
`python3 scripts/steward_workbook.py --mode init [--repo <project path>]` and follow its output.
Use `<main checkout root>/.local/steward/<topic>.md` shared across worktrees unless the project overrides it.
Keep the goal in the workbook title and use `<short name> steward` as the thread title. Registration adds the hat.
Recover current stages and outstanding user actions from `bb status`, existing threads, plans and Git history.
Create and link a missing ledger. Backfill only verifiable results and identify gaps.
Use the [legacy instructions](legacy-sources.md) for remote Git sources or historical running logs.

Keep the three sections in order. Write `none` for an empty section. Replace examples before validating.
Section headings, the `←` state keywords, the to-do table header, the to-do status values (`open`/`done`), the
"why only the user" categories and `not blocking` are literals parsed by `scripts/`. Free-text content in `<…>`
placeholders may be written in any language. Existing workbooks and ledgers in the earlier Chinese vocabulary stay
valid and keep their language.

```markdown
# <goal in one sentence>

Updated: <YYYY-MM-DD>; per-item status, results and material in [Requirements ledger](<topic>-requirements.md).

## Route

- [x] <Stage 1: one sentence on the output>
- [ ] <Stage 2> ← in progress thr_xxx
- [ ] <Stage 3> ← waiting on user
- [ ] <Stage 4> ← scheduled <MM-DD HH:MM> <what to do at that time>
- [ ] <Stage 5> ← after <Stage 2>: <which output of Stage 2 it needs>

## Key decisions

- <YYYY-MM-DD> <decision in one sentence>. Reason: <one sentence>. Impact: <which stages or modules>.

## User to-dos

| ID | Status | Item | Background | Recommendation | Why only the user | Blocks | Raised | Done |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| D1 | open | <what to do> | <what it is, why the user must do it now, what happens if not; no internal codenames> | <recommended answer> | physical device: <device or session only the user has> | <Stage 3> | <YYYY-MM-DD> | — |
| D2 | open | <what to do> | ... | ... | credentials: <token or permission only the user holds> | not blocking | <YYYY-MM-DD> | — |
| D3 | done | <what to do> | ... | — | ... | ... | <YYYY-MM-DD> | — |
```

## Workbook entries

**Route.** Keep one line per stage, including confirmed work across turns. Link the roadmap or task list
for details. Show parallel work and dependencies. Use one literal state after `←` on each open line.

- `in progress thr_xxx` names the active thread.
- `waiting on user` requires an open to-do naming the stage number or title in `Blocks`.
- `scheduled MM-DD HH:MM <what>` names a timed action or recheck.
- `after <item>: <dependent output>` names a prerequisite, shared resource or sequencing constraint.
  Reassess it when the predecessor finishes.

Close a stage with its result. Give remaining authorized work a new line and user decisions their own
to-dos. Move work the user explicitly postponed out of the route and record that decision. Keep
intermediate logs, quotas and commit lists in the tracker or Git.

**Key decisions.** Keep a settled choice only while it constrains current work or operations, a successor
would otherwise redo or reverse work, and code, Git or docs cannot supply it. Link existing ADRs or decision
registers. Replace superseded entries in place, marking obsolete plans or handoffs in the same turn.
Keep the original request and outcome in the ledger. On size warnings move details out and retain all
binding decisions, open stages and dependencies.

**User to-dos.** Assign increasing IDs (`D1`, `D2`, …) and keep them stable. Explain the choice or action,
urgency, consequence of waiting and recommendation in plain language. Begin `Why only the user` with
`<category>: <detail>`. Use `direction` for unresolved plan decisions, `credentials`, `physical device`
(including offline sessions), `external communication`, `irreversible launch` or `user reserved` (only matters
the user explicitly reserved). Put `not blocking` in `Blocks` when applicable. Mark `done` on user confirmation
or verification and keep the row through its first commit.

When one project has several stewards, to-do numbers carry this steward's short prefix (e.g. `HST-D1`); conventions
shared by all stewards go in `shared-conventions.md` in the same directory, and key decisions hold one line
`- Shared conventions: see [shared conventions](shared-conventions.md).`
When a shared convention changes, update it once and notify only the affected serving stewards
after [checking ownership](lifecycle.md#ownership).

## Saving changes

After each workbook edit run `python3 scripts/steward_workbook.py --mode verify --compact --file <workbook>`.
For live reconciliation run `python3 scripts/steward_workbook.py --mode reconcile --live --file <workbook>`.
Keep generated time comments.
Let the formatter set dates and ordering. Supply missing historical times only from verified records.
Commit locally after validation. Find compacted entries with `git log -p -- <workbook>`.
Use `verify` with `--dry-run` to preview, `--ledger` for another ledger, `--json` for diagnostics or
`--json --verbose-warnings` to see each historical timestamp warning.
For a Git-ref source edit the actual file on its branch and commit and push per project rules.
Remote snapshots stay read-only.

Add the routing line to the project's `AGENTS.md` and commit it per project conventions.

```markdown
The steward workbook is at `.local/steward/<topic>.md` under the main checkout root (a local directory, ignored by git, not in the repo); if missing, create it with bb-steward init; if present, read it first and report only open user to-dos.
```

## Requirement ledger template

Link `.local/steward/<topic>-requirements.md` in the workbook header. Keep one table per period with
the literal heading pattern and columns below. The ledger has no workbook size limit.

```markdown
# <goal>: user requirement ledger

## <YYYY-MM-DD> onward (<topic>)

| Date | Requirement | Status | Result | Material |
| --- | --- | --- | --- | --- |
| <MM-DD> | <one independent request from the user> | In progress | <current progress or dependency> | — |
| 10-27 | Optimize CI performance | Done | CI 21→8 min (-62%), docs-only check 52 s | [PR #117](https://github.com/example/project/pull/117) |
```

| Status | What to record |
| --- | --- |
| Done | Accepted output and its actual effect |
| Adopted | The accepted convention and where it was written |
| Partially adopted | What was accepted, what was declined and where the rest went |
| In progress | Current progress or dependency |
| Awaiting user | The action or question matching an open workbook to-do |
| Superseded | The replacement requirement or matter |
| Excluded | Why the request is no longer pursued |

Quantify the result when possible or describe the concrete change and scope. For `Done` and `Adopted`
provide a working link, file path, commit, PR or the literal `session reply` (optional date).
State the scope of local evidence and expiry of previews. Verify reachability and substance yourself.
After each ledger edit run `python3 scripts/steward_workbook.py --mode ledger-check --file <ledger>`
and commit on success. Add `--json` for detailed errors.
