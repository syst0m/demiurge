#!/usr/bin/env python3
"""
test_sync_bundles.py - tests for the scripts/sync_bundles.py forwarder.

agent-skills owns the materializer and its behaviour tests. These tests cover the forwarder
against a stand-in script, so they run in CI, which has no agent-skills checkout.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "sync_bundles.py"

STAND_IN = "import json, sys\nprint(json.dumps(sys.argv[1:]))\nsys.exit(3)\n"

sys.path.insert(0, str(HERE))
from sync_bundles import canonical_script  # noqa: E402


def registry_original() -> Path | None:
    """plugin_registry.py of the agent-skills checkout that the forwarder runs."""
    script = canonical_script()
    original = script.with_name("plugin_registry.py") if script else None
    return original if original and original.is_file() else None


def git(*args: str, cwd: Path) -> None:
    """git in a scratch folder, free of the variables that tie a hook's git calls to its repo."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    subprocess.run(["git", "-c", "user.email=t@example.invalid", "-c", "user.name=t", *args],
                   cwd=cwd, capture_output=True, text=True, check=True, env=env)


class Forwarder(unittest.TestCase):
    """Copies the forwarder into a temp tree, so no real checkout is found by accident."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="forwarder-test-")).resolve()
        self.repo = self.tmp / "work" / "demiurge"
        (self.repo / "scripts").mkdir(parents=True)
        self.script = self.repo / "scripts" / "sync_bundles.py"
        shutil.copy(SCRIPT, self.script)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def add_canonical(self, root: Path) -> Path:
        script = root / "scripts" / "sync_bundles.py"
        script.parent.mkdir(parents=True)
        script.write_text(STAND_IN, encoding="utf-8")
        return root

    def run_forwarder(self, *args, agent_skills: Path | None = None, extra_env: dict | None = None):
        env = {k: v for k, v in os.environ.items() if k != "DEMIURGE_AGENT_SKILLS"}
        env.update(extra_env or {})
        env["HOME"] = env["USERPROFILE"] = str(self.tmp / "home")
        if agent_skills is not None:
            env["DEMIURGE_AGENT_SKILLS"] = str(agent_skills)
        return subprocess.run([sys.executable, str(self.script), *args],
                              capture_output=True, text=True, env=env)

    def test_sibling_checkout_gets_this_repo_as_project(self):
        self.add_canonical(self.repo.parent / "agent-skills")
        out = self.run_forwarder("--bundle", "baseline-coding", "--check")
        self.assertEqual(out.returncode, 3, out.stderr)
        self.assertEqual(json.loads(out.stdout),
                         ["--project", str(self.repo), "--bundle", "baseline-coding", "--check"])

    def add_linked_worktree(self) -> Path:
        """Makes self.repo a git repo and returns a worktree of it that holds the forwarder."""
        git("init", "-q", cwd=self.repo)
        git("commit", "-q", "--allow-empty", "-m", "init", cwd=self.repo)
        worktree = self.tmp / "elsewhere" / "wt-demiurge"
        git("worktree", "add", "-q", "--detach", str(worktree), cwd=self.repo)
        (worktree / "scripts").mkdir()
        self.script = worktree / "scripts" / "sync_bundles.py"
        shutil.copy(SCRIPT, self.script)
        return worktree

    def test_linked_worktree_uses_the_sibling_of_the_main_checkout(self):
        worktree = self.add_linked_worktree()
        self.add_canonical(self.repo.parent / "agent-skills")
        competing = self.add_canonical(worktree.parent / "agent-skills")
        (competing / "scripts" / "sync_bundles.py").write_text("print('competing')\n",
                                                               encoding="utf-8")
        out = self.run_forwarder("--check")
        self.assertEqual(out.returncode, 3, out.stdout + out.stderr)
        self.assertEqual(json.loads(out.stdout), ["--project", str(worktree), "--check"])

    def test_git_variables_set_by_a_hook_do_not_move_the_main_checkout(self):
        worktree = self.add_linked_worktree()
        self.add_canonical(self.repo.parent / "agent-skills")
        other = self.tmp / "third" / "other"
        other.mkdir(parents=True)
        git("init", "-q", cwd=other)
        for name in ("GIT_DIR", "GIT_COMMON_DIR"):
            with self.subTest(name):
                out = self.run_forwarder("--check", extra_env={name: str(other / ".git")})
                self.assertEqual(out.returncode, 3, out.stdout + out.stderr)
                self.assertEqual(json.loads(out.stdout),
                                 ["--project", str(worktree), "--check"])

    def test_a_project_argument_from_the_caller_comes_last_and_wins(self):
        self.add_canonical(self.repo.parent / "agent-skills")
        forwarded = json.loads(self.run_forwarder("--project", "other").stdout)
        self.assertEqual(forwarded, ["--project", str(self.repo), "--project", "other"])

    def test_environment_variable_wins_over_the_sibling(self):
        self.add_canonical(self.repo.parent / "agent-skills")
        chosen = self.tmp / "chosen"
        self.add_canonical(chosen)
        (chosen / "scripts" / "sync_bundles.py").write_text("print('chosen')\n", encoding="utf-8")
        out = self.run_forwarder(agent_skills=chosen)
        self.assertEqual(out.stdout.strip(), "chosen")

    def test_no_fixed_path_is_searched(self):
        self.add_canonical(self.tmp / "home" / "Documents" / "code" / "agent-skills")
        out = self.run_forwarder("--check")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("NOTE", out.stderr)

    def test_check_without_agent_skills_notes_it_and_passes(self):
        out = self.run_forwarder("--bundle", "baseline-coding", "--check")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("NOTE", out.stderr)

    def test_apply_without_agent_skills_fails(self):
        out = self.run_forwarder("--apply")
        self.assertEqual(out.returncode, 2)
        self.assertIn("ERROR", out.stderr)


@unittest.skipUnless(registry_original(), "no agent-skills checkout that holds plugin_registry.py")
class RegistryCopy(unittest.TestCase):
    def test_plugin_registry_matches_the_agent_skills_original(self):
        def text(path: Path) -> str:
            return path.read_text(encoding="utf-8").replace("\r\n", "\n")

        original = registry_original()
        self.assertEqual(text(HERE / "plugin_registry.py"), text(original),
                         f"copy {original} over scripts/plugin_registry.py")


if __name__ == "__main__":
    unittest.main(verbosity=2)
