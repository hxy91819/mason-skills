---
name: use-worktree
description: Create one isolated Git worktree for the current task and clean it up after delivery.
disable-model-invocation: true
triggers:
  - user
---

# Use Worktree

Use this skill only when the user explicitly invokes it. The invocation authorizes creating, managing, and cleaning up one worktree and branch owned by the current task.

## Location Convention

- Path: `<repo-root>/.worktrees/<task-name>`
- Exclude: Ensure `/.worktrees/` is recorded in `.git/info/exclude` once so task worktrees remain ignored.

## Workflow

1. **Start**: Check current workspace status. Create the task branch and worktree under `.worktrees/<task-name>` from the target remote default branch (e.g. `origin/main`).
2. **Work**: Perform all edits, tests, commits, and pushes inside the task worktree. Never use `git stash`.
3. **Clean Up**: Once the work is merged into the target branch or a PR/MR is submitted with its commits pushed to remote, clean up:
   - Remove the task worktree and delete its local branch.
   - For squash- or rebase-merged GitHub PRs where `git branch -d` rejects the branch, run `scripts/git-prune-merged-prs --repo <repo> [--dry-run] [<branch>...]` from this skill directory: it verifies that the local branch tip SHA equals the latest merged PR's `headRefOid` via `gh pr list --state merged --head <branch>` before deleting the local branch, and skips any branch with unmerged commits or an active worktree checkout.
   - Never use `--force` on `git worktree remove`. If the worktree is dirty or commits are not durably pushed, keep it intact and report the path.
