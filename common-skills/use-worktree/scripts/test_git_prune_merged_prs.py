"""Unit tests for git-prune-merged-prs."""

from __future__ import annotations

import importlib.machinery
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

SCRIPT_PATH = Path(__file__).resolve().parent / "git-prune-merged-prs"
LOADER = importlib.machinery.SourceFileLoader("git_prune_merged_prs", str(SCRIPT_PATH))
SPEC = importlib.util.spec_from_loader(LOADER.name, LOADER)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def git(cwd: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout.strip()


class GitPruneMergedPrsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name) / "repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")
        git(self.repo, "config", "user.name", "Test")
        git(self.repo, "config", "user.email", "test@example.com")
        (self.repo / "a.txt").write_text("base\n")
        git(self.repo, "add", "a.txt")
        git(self.repo, "commit", "-qm", "base")

    def _make_branch(self, name: str, content: str) -> str:
        git(self.repo, "checkout", "-q", "-b", name, "main")
        (self.repo / f"{name.replace('/', '_')}.txt").write_text(content)
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-qm", f"commit {name}")
        sha = git(self.repo, "rev-parse", "HEAD")
        git(self.repo, "checkout", "-q", "main")
        return sha

    def test_prunes_only_exact_sha_matched_merged_prs(self):
        sha_ok = self._make_branch("fix/squashed-ok", "ok\n")
        sha_mismatch = self._make_branch("fix/extra-commits", "extra\n")
        self._make_branch("fix/unmerged", "wip\n")

        pr_map = {
            "fix/squashed-ok": [
                {
                    "number": 10,
                    "headRefOid": "0000000000000000000000000000000000000000",
                    "mergedAt": "2026-12-10T00:00:00Z",
                    "url": "https://github.com/o/r/pull/10",
                    "baseRefName": "main",
                },
                {
                    "number": 12,
                    "headRefOid": sha_ok,
                    "mergedAt": "2026-12-17T06:00:00Z",
                    "url": "https://github.com/o/r/pull/12",
                    "baseRefName": "main",
                },
            ],
            "fix/extra-commits": [
                {
                    "number": 11,
                    "headRefOid": "1111111111111111111111111111111111111111",
                    "mergedAt": "2026-12-16T06:00:00Z",
                    "url": "https://github.com/o/r/pull/11",
                    "baseRefName": "main",
                }
            ],
            "fix/unmerged": [],
        }

        def runner(cmd: list[str], cwd: Path):
            if cmd[0] == "gh":
                branch = cmd[cmd.index("--head") + 1]
                return subprocess.CompletedProcess(
                    cmd, 0, json.dumps(pr_map.get(branch, [])), ""
                )
            return MODULE.run_cmd(cmd, cwd)

        dry = MODULE.prune_merged_prs(self.repo, dry_run=True, runner=runner)
        by_branch = {r["branch"]: r for r in dry}
        self.assertEqual(by_branch["fix/squashed-ok"]["action"], "would_delete")
        self.assertEqual(by_branch["fix/extra-commits"]["reason"], "sha_mismatch")
        self.assertEqual(by_branch["fix/unmerged"]["reason"], "no_merged_pr")
        # Dry run kept all branches
        self.assertEqual(git(self.repo, "rev-parse", "refs/heads/fix/squashed-ok"), sha_ok)

        real = MODULE.prune_merged_prs(self.repo, dry_run=False, runner=runner)
        real_by_branch = {r["branch"]: r for r in real}
        self.assertEqual(real_by_branch["fix/squashed-ok"]["action"], "deleted")
        self.assertEqual(real_by_branch["fix/extra-commits"]["action"], "skipped")
        self.assertEqual(real_by_branch["fix/unmerged"]["action"], "skipped")
        branches_after = MODULE.list_local_branches(self.repo)
        self.assertNotIn("fix/squashed-ok", branches_after)
        self.assertIn("fix/extra-commits", branches_after)
        self.assertIn("fix/unmerged", branches_after)
        self.assertEqual(
            git(self.repo, "rev-parse", "refs/heads/fix/extra-commits"), sha_mismatch
        )

    def test_refuses_branch_checked_out_in_worktree(self):
        sha = self._make_branch("feat/active-wt", "active\n")
        wt = Path(self.tmp.name) / "wt-active"
        git(self.repo, "worktree", "add", "-q", str(wt), "feat/active-wt")
        self.addCleanup(git, self.repo, "worktree", "remove", "--force", str(wt))

        def runner(cmd: list[str], cwd: Path):
            if cmd[0] == "gh":
                return subprocess.CompletedProcess(
                    cmd,
                    0,
                    json.dumps(
                        [
                            {
                                "number": 99,
                                "headRefOid": sha,
                                "mergedAt": "2026-12-17T08:00:00Z",
                                "url": "https://github.com/o/r/pull/99",
                                "baseRefName": "main",
                            }
                        ]
                    ),
                    "",
                )
            return MODULE.run_cmd(cmd, cwd)

        res = MODULE.prune_merged_prs(
            self.repo, ["feat/active-wt"], dry_run=False, runner=runner
        )
        self.assertEqual(res[0]["action"], "skipped")
        self.assertEqual(res[0]["reason"], "checked_out_in_worktree")
        self.assertIn("feat/active-wt", MODULE.list_local_branches(self.repo))


if __name__ == "__main__":
    unittest.main()
