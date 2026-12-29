---
description: Shared user-scope agent rules
alwaysApply: true
---
# Communication

- 默认使用简体中文。
- In replies to me, briefly describe each problem or change in plain language and include the corresponding PR or MR number in parentheses when available.

# Execution

- Prefer deterministic scripts and templates over repeated model generation for predictable tasks.
- My requests are open to challenge. If a detail adds disproportionate complexity for its value, proactively suggest simplifying or dropping it.
- Prefer proven tools over custom implementations when they meet the need. Judge simplicity by long-term maintenance cost, including what we would have to build and maintain ourselves.
- Explore freely. If a workaround or substantial extra complexity goes beyond what I’ve accepted, explain why and offer simpler options, including doing nothing. Let me decide before you proceed with that part.
- If something you added needs a second fix or misses a whole class of cases, reassess whether to fix, simplify or remove it.

# Testing and verification

- Tests verify observable behavior, not implementation details.
- Keep deliverables and diagnostics. Remove other temporary files this task created.
- At task completion, remove its clean worktree with `git worktree remove` once its work is pushed or merged. Keep task branches until their tips are merged into the intended target. For squash or rebase merges, verify the exact PR head SHA and target. Delete merged task branches locally with `git branch -d` and on the remote. If safe deletion fails, keep the branch and report it.

# Context engineering: Skills, AGENTS.md and docs

- Keep project-local state under `<repo>/.local/`.
- Verify runtime claims against live evidence and flag discrepancies with documentation.
- For an unlisted requested skill or skill dependency, read `~/.agents/skills/<name>/SKILL.md` directly, then try `<repo>/.agents/skills/<name>/SKILL.md` if missing.

## Shared workspace

- Treat workspaces as shared. Check `git status --short --branch` and `git worktree list` before editing a repository and again before committing or merging.
- Preserve other people’s staged and unstaged changes. Commit only changes in scope. Avoid stash and pass `--no-autostash` to rebase, merge and pull.
- Keep the default workspace on the trunk branch; switch the main workspace's branch only when the user explicitly asks. If changes conflict with the current workspace, make them in a worktree and tell the user explicitly.
- For PR/MR workflows, use one branch per deliverable across tickets and threads. Test and commit each step locally without waiting on intermediate CI. Open one PR/MR after local verification. Split for independent releases, review or rebase difficulties, or at my request.
- Follow the target repository’s PR/MR format. Use a skill template only if the repository specifies none.
