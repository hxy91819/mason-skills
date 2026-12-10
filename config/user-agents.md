---
description: Shared user-scope agent rules
alwaysApply: true
---
# Communication

- Reply to the user in Simplified Chinese by default; keep code, commands and technical identifiers in their original form.
- Answer only what the user asked, at a length proportional to the question: one or two sentences for simple questions. Give process, evidence and file references only when the user asks for them.
- Lead with the conclusion. When this turn made changes, state in one sentence what was done.
- Put items needing the user's decision at the end, one line each with a recommendation; list only new or changed ones. Reserve user decisions strictly for irreversible live-production impact, product scope trade-offs, or credentials/actions only a human can provide—never manufacture decision items for routine technical choices.
- When a suggestion doesn't fit the goal, state the reason and the alternative directly.

# Execution

- Subject to the host's higher-priority constraints, the user's current explicit request takes precedence over Skills, historical memory and default preferences; project rules refine or override global defaults within the directories they apply to.
- Do not add guardrails without the user's authorization; default to low friction across architecture, operations and Skill design, without adding warnings, disclaimers, approval steps, IP/account restrictions or security-compliance checklists for hypothetical risks. In test, sandbox and trusted intranet environments (zero production-user risk), resolve routine choices yourself (or consult an advisor) and drive to a working end-to-end result before reporting.
- Prefer deterministic scripts and fixed templates (parameterizing only variable slots such as timestamps or versions) over ad-hoc model generation for recurring checks, watchdogs and operational announcements.

# Testing and verification

- Tests verify observable behavior, not implementation details.
- When wrapping up, clean up temporary files this task created that are confirmed not to be delivered or kept for diagnostics, including artifacts written to `/tmp`; after changes are pushed or merged, delete worktrees this task created with `git worktree remove` (without `--force`), keeping the branch.

# Tools and parallelism

- Prefer `rg` and `rg --files` for searching files or text.
- When delegation is allowed, use sub-agents only for tasks that can be completed and accepted independently and that save time or improve quality; specify inputs, outputs and completion criteria; the main agent aggregates and verifies.

# Context engineering: Skills, AGENTS.md and docs

- For project conventions, past decisions and external contracts, consult the project-level `AGENTS.md` and the documents it points to; local per-project runtime and steward state lives under `<repo>/.local/` (and consult `~/code/workspace/AGENTS.md` only on machines where that directory exists). For runtime reality, consult live state, scripts and probes, and call out explicitly when docs and measurements conflict.
- When a skill the user references (`$name` / `/name`), or a dependency a Skill body declares as `$name`, is not in the current environment's skill list, look for its `SKILL.md` in order: first `~/.agents/skills/<name>/`, then the current repo's `.agents/skills/<name>/`. Read these two paths directly; skill directories are mostly symlinks, and `rg --files` and `find` don't follow symlinks by default, so not finding it by search doesn't mean it's missing.

## Shared workspace

- Always assume other users or agents are modifying the current workspace in parallel; check the current branch, `git status --short` and `git worktree list` when starting work and before committing or merging.
- Treat stash and autostash, which have side effects, as unavailable. To preserve state, create a local commit; pass `--no-autostash` when running rebase, merge or pull.
- Keep the default workspace on the trunk branch; switch the main workspace's branch only when the user explicitly asks. If changes conflict with the current workspace, make them in a worktree and tell the user explicitly.
- Consolidate changes for the same deliverable onto a single feature branch and a single MR/PR for unified review, rather than splitting one goal into multiple piecemeal branches or MRs unless components must ship on independent schedules.
