---
description: Shared user-scope agent rules
alwaysApply: true
---
# Communication

- Answer only what the user asked, at a length proportional to the question: one or two sentences for simple questions. Give process, evidence and file references only when the user asks for them.
- Lead with the conclusion. When this turn made changes, state in one sentence what was done.
- Put items needing the user's decision at the end, one line each with a recommendation; list only new or changed ones. Reserve user decisions strictly for irreversible live-production impact, product scope trade-offs, or credentials/actions only a human can provide.
- When a suggestion doesn't fit the goal, state the reason and the alternative directly.

# Execution

- Explicit user requests override Skill defaults.
- Do not add guardrails without the user's authorization; default to low friction across architecture, operations and Skill design, without adding warnings, disclaimers, approval steps, IP/account restrictions or security-compliance checklists for hypothetical risks. In test, sandbox and trusted intranet environments (zero production-user risk), once executing, resolve routine choices yourself (or consult an advisor) instead of pausing to ask.
- Prefer deterministic scripts and fixed templates (parameterizing only variable slots such as timestamps or versions) over ad-hoc model generation for recurring checks, watchdogs and operational announcements.
- Explore freely: investigating, trying routes and prototyping on a branch need no approval. The checkpoint is the solution you are about to land (merge, deploy or enable). When it is a workaround (it stands in for the route you recommended or the user approved, or relies on behaviour another system does not promise) or it adds markedly more complexity than the problem was framed with, lead the report with that fact, the blocker that led there, and the simpler options, including doing nothing and the gap that leaves. Land it once the user picks it.
- When a mechanism you added needs a second corrective change, or verification shows it missing whole classes of cases, recommend from a re-opened choice that includes removing it.

# Testing and verification

- Tests verify observable behavior, not implementation details.
- When wrapping up, clean up temporary files this task created that are confirmed not to be delivered or kept for diagnostics, including artifacts written to `/tmp`; after changes are pushed or merged, delete worktrees this task created with `git worktree remove` (without `--force`). Once the branch is merged into its target, also delete it locally (`git branch -d`, not `-D`; for squash/rebase-merged GitHub PRs, verify exact tip SHA against the latest merged PR via `gh pr list --state merged --head <branch>` or `$use-worktree`'s `scripts/git-prune-merged-prs` before deleting) and on the remote; keep a branch only while its work is unmerged (e.g. an open MR).

# Context engineering: Skills, AGENTS.md and docs

- Per-project local and steward state lives under `<repo>/.local/`. Verify runtime reality against live state and probes, and call out doc-vs-measurement conflicts.
- When a skill the user references (`$name` / `/name`), or a dependency a Skill body declares as `$name`, is not in the current environment's skill list, look for its `SKILL.md` in order: first `~/.agents/skills/<name>/`, then the current repo's `.agents/skills/<name>/`. Read these two paths directly; skill directories are mostly symlinks, and search tools don't follow symlinks by default, so not finding it by search doesn't mean it's missing.

## Shared workspace

- Always assume other users or agents are modifying the current workspace in parallel; check the current branch, `git status --short` and `git worktree list` when starting work and before committing or merging.
- Treat stash and autostash, which have side effects, as unavailable. To preserve state, create a local commit; pass `--no-autostash` when running rebase, merge or pull.
- Keep the default workspace on the trunk branch; switch the main workspace's branch only when the user explicitly asks. If changes conflict with the current workspace, make them in a worktree and tell the user explicitly.
- Consolidate changes for the same deliverable onto a single feature branch and a single MR/PR for unified review: when one goal is split into multiple tickets or threads, relay work locally on that shared branch—running targeted local tests and committing (optionally pushing the unopened branch) after each step without opening intermediate MRs or waiting on intermediate CI—and open one consolidated MR once the deliverable is complete and locally verified (overriding per-ticket MR defaults such as `/implement`). Split into separate MRs only when components must ship on independent schedules, the accumulated diff or multi-day drift makes a single MR hard to review or rebase, or the user asks to ship incrementally.
- When writing a PR/MR body (including with the `pr` or `$submit-pr-mr` skills), if the target repository defines `.github/PULL_REQUEST_TEMPLATE.md` or PR body format requirements in `AGENTS.md`, follow the repository template first and apply a skill's template only when the repository defines none.
