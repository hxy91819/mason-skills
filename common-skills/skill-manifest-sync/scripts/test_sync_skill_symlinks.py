import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


@unittest.skipUnless(os.name == "posix", "POSIX command installation")
class DispatchInstallTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.bin_dir = self.home / ".local" / "bin"
        self.link = self.bin_dir / "bb-dispatch"
        self.env = {**os.environ, "HOME": str(self.home)}

    def sync(self, mode):
        return subprocess.run(
            [sys.executable, str(Path(__file__).with_name("sync_skill_symlinks.py")),
             "--mode", mode, "--bb-dispatch-only"],
            env=self.env, capture_output=True, text=True, timeout=10,
        )

    def test_install_is_idempotent_and_command_resolves_in_fresh_shell(self):
        self.assertEqual(self.sync("check").returncode, 1)
        self.assertFalse(self.bin_dir.exists())
        for mode in ("apply", "apply", "check"):
            result = self.sync(mode)
            self.assertEqual(result.returncode, 0, result.stderr)
        shell = subprocess.run(
            ["sh", "-c", 'PATH="$HOME/.local/bin:$PATH"; command -v bb-dispatch && bb-dispatch --help'],
            env={**self.env, "PATH": f"{Path(sys.executable).parent}:/usr/bin:/bin"},
            capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(shell.returncode, 0, shell.stderr)
        self.assertEqual(shell.stdout.splitlines()[0], str(self.link))
        self.assertFalse((self.home / ".agents").exists())

    def test_existing_command_is_preserved(self):
        self.bin_dir.mkdir(parents=True)
        self.link.write_text("existing command")
        self.assertEqual(self.sync("apply").returncode, 1)
        self.assertEqual(self.link.read_text(), "existing command")


@unittest.skipUnless(os.name == "posix", "POSIX symlinks")
class SkillInstallTests(unittest.TestCase):
    def test_missing_source_shows_fork_once_and_links_follow_updates(self):
        import yaml

        script = Path(__file__).resolve().with_name("sync_skill_symlinks.py")
        repo = script.parents[3]
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            # Isolate the default sibling lookup from the developer's own Matt checkout.
            isolated = home / "mason-skills" / script.relative_to(repo)
            isolated.parent.mkdir(parents=True)
            isolated.write_bytes(script.read_bytes())
            data = yaml.safe_load((repo / "config/skill-symlinks.yaml").read_text())
            data["skills"] = [s for s in data["skills"] if s.get("source") == "mattpocock-skills"]
            manifest = home / "manifest.yaml"
            manifest.write_text(yaml.safe_dump(data))
            root = home / "links"
            env = {**os.environ, "HOME": str(home), "SKILL_SOURCE_MATTPOCOCK_SKILLS_DIR": "",
                   "SKILL_SOURCES_DIR": ""}
            cmd = [sys.executable, str(isolated), "--manifest", str(manifest),
                   "--skills-dir", str(root), "--mode"]
            missing = subprocess.run(cmd + ["check"], env=env, capture_output=True, text=True)
            self.assertEqual(missing.returncode, 1, missing.stderr)
            self.assertEqual(missing.stdout.count("https://github.com/hxy91819/skills.git"), 1)
            fork = home / "mattpocock-skills"
            self.assertFalse(fork.exists())
            for skill in data["skills"]:
                folder = fork / "skills/engineering" / skill["name"]
                folder.mkdir(parents=True)
                (folder / "SKILL.md").write_text("initial")
            subprocess.run(cmd + ["apply"], env=env, capture_output=True, check=True)
            setup = "setup-matt-pocock-skills"
            (fork / "skills/engineering" / setup / "SKILL.md").write_text("updated")
            self.assertTrue((root / setup).is_symlink())
            self.assertEqual((root / setup / "SKILL.md").read_text(), "updated")
            subprocess.run(cmd + ["check"], env=env, capture_output=True, check=True)

    def test_register_and_sync_both_local_skill_directories(self):
        script = Path(__file__).resolve().with_name("sync_skill_symlinks.py")
        repo = script.parents[3]
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "skills"
            cmd = [sys.executable, str(script), "--skills-dir", str(root),
                   "--manifest", str(Path(temp) / "manifest.yaml")]
            skills = {"to-plan": "dev-skills", "bb-model-routing": "common-skills"}
            for name in skills:
                subprocess.run(cmd + ["--mode", "register", "--skill", name], check=True,
                               capture_output=True)
            for mode in ("apply", "apply", "check"):
                subprocess.run(cmd + ["--mode", mode], check=True, capture_output=True)
            for name, folder in skills.items():
                self.assertTrue((root / name).is_symlink())
                self.assertTrue((root / name / "SKILL.md").samefile(repo / folder / name / "SKILL.md"))

    def test_pull_migrates_matt_workflow_and_preserves_other_links(self):
        import yaml

        repo = Path(__file__).resolve().parents[3]
        script = Path(__file__).with_name("sync_skill_symlinks.py").resolve()
        manifest = yaml.safe_load((repo / "config/skill-symlinks.yaml").read_text())
        old = {"to-spec", "to-tickets", "implement", "implement-spec", "code-review"}
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp).resolve()
            root = home / ".agents/skills"
            root.mkdir(parents=True)
            matt = home / "matt"
            env = {**os.environ, "HOME": str(home), "AGENTS_HOME": str(root.parent),
                   "SKILL_SOURCE_MATTPOCOCK_SKILLS_DIR": str(matt)}
            for name in old | {s["name"] for s in manifest["skills"] if s.get("source") == "mattpocock-skills"}:
                target = matt / "skills/engineering" / name
                target.mkdir(parents=True)
                (target / "SKILL.md").touch()
                if name in old or name == "grill-me":
                    (root / name).symlink_to(target)
            # A relative link into a retired bucket may outlive the upstream directory.
            (root / "implement-spec").unlink()
            (root / "implement-spec").symlink_to("../../matt/skills/in-progress/implement-spec")
            # These were explicitly retained on some older machines.
            (root.parent / "skill-sync-whitelist.yaml").write_text(
                "whitelist:\n- name: implement-spec\n- name: code-review\n")
            check = [sys.executable, str(script), "--mode", "check"]
            preview = subprocess.run(check, env=env, capture_output=True, text=True)
            self.assertEqual(preview.returncode, 1)
            self.assertIn("[fix] implement:", preview.stdout)
            for n in old - {"implement"}:
                self.assertIn(f"[retire] {n}:", preview.stdout)
            self.assertTrue(all((root / n).is_symlink() for n in old))
            for hook, args in [("post-merge", ["0"]), ("post-rewrite", ["rebase"])]:
                subprocess.run([str(repo / ".githooks" / hook), *args], cwd=repo,
                               env=env, check=True, capture_output=True)
                subprocess.run(check, env=env, check=True, capture_output=True)
                for n in ("to-plan", "review-plan", "implement", "review-code"):
                    self.assertTrue((root / n).samefile(repo / "dev-skills" / n))
                for n in old - {"implement"}:
                    self.assertFalse(os.path.lexists(root / n))
                for n in ("grill-me", "grill-with-docs", "grilling", "domain-modeling"):
                    self.assertTrue((root / n).samefile(matt / "skills/engineering" / n))
            for name in old:
                self.assertTrue((matt / "skills/engineering" / name / "SKILL.md").is_file())
            (root / "to-spec").mkdir()
            (home / "relay").symlink_to(matt / "skills/engineering/to-tickets")
            (root / "to-tickets").symlink_to("../../relay")
            (root / "custom").symlink_to(matt / "skills/engineering/custom")
            (root / "code-review").symlink_to(home / "other-repo")
            (root / "implement").unlink()
            (root / "implement").symlink_to(home / "another-implement")
            result = subprocess.run([sys.executable, str(script), "--mode", "apply"],
                                    input="", text=True, env=env, capture_output=True)
            self.assertEqual(result.returncode, 1)
            self.assertTrue((root / "to-spec").is_dir())
            self.assertEqual(os.readlink(root / "to-tickets"), "../../relay")
            self.assertTrue((root / "custom").is_symlink())
            self.assertEqual(os.readlink(root / "code-review"), str(home / "other-repo"))
            self.assertEqual(os.readlink(root / "implement"), str(home / "another-implement"))
