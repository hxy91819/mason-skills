# Legacy sources: Git-ref workbooks and historical running logs

Only two kinds of old projects read this: those whose workbook still lives in the project repository with a remote
branch as the source of truth, and those whose requirement ledger continues an existing Markdown historical running
log. Local offline workbooks (`.local/steward/`) are not affected.

## Git-ref mode

When the workbook's source of truth is a remote branch and the main worktree is not on that branch, pass `--ref` at
registration:

```bash
python3 scripts/steward_watch.py register --workbook <workbook path> --ref origin/<branch> [--name <short name>]
```

- The watchdog keeps the original thread and host ownership, and Git's remote/branch is also part of
  same-goal matching: a new thread taking over a Git goal must pass the same `--ref` explicitly; when the same thread
  re-registers without it, the original ref is kept and the binding is not released.
- Deterministic checks: `python3 scripts/steward_workbook.py --mode check --repo <absolute repo path> --ref origin/<branch> --file <repo-relative path>`;
  `ledger-check` supports the same. When an operation has already pinned a SHA, use `--revision <40-char SHA>` instead
  of `--ref`; the output snapshot names that version and does not claim to be latest. Git sources do not support
  `should-commit`; commit decisions apply to the locally edited workbook.
- When `init` finds the target empty and the project has `docs/steward/`, it copies the old files and keeps the
  original copies; follow its prompts to delete the old copies via MR and update the routing line in the project
  `AGENTS.md`.

## Historical running log

When an existing Markdown historical running log is kept with the user's confirmation, the workbook header is marked
exactly `[Requirements ledger (history log)](relative-index.md)` (the label is a literal the script matches), keeping the old ledger
and index links, not rewriting them into the five-column table or inventing status statistics. The platform can view
the index and its relative ledger links, and marks standard statistics as not applicable.

- `ledger-check --ledger-kind history` returns not-applicable with no standard statistics; standard ledgers still use
  the default validation.
- The watchdog does not check historical running logs for stale recording, and takeover gives no `ledger_gap`;
  takeover proceeds as "without `ledger_gap`".
- A header without a ledger entry is a gap to fill; passing the structure check does not mean the entry is present.
