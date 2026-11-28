#!/usr/bin/env python3
"""
sync_bundles.py - forwards to the bundle materializer that agent-skills owns.

agent-skills/scripts/sync_bundles.py is the one implementation. This file runs it with this
repo as the project, so the path that CI and the hooks name keeps working. Every argument
passes through, and a --project from the caller wins.

Search order for agent-skills: $DEMIURGE_AGENT_SKILLS, the sibling folder of the main checkout
of this repo, then ~/Documents/code/agent-skills.

Exit codes are those of the canonical script. Without an agent-skills checkout, a check
prints a NOTE and exits 0 (public CI cannot read the private repo), and --apply exits 2.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Optional, Sequence

REPO = Path(__file__).resolve().parent.parent
# Git sets these for a hook. With them set, `git -C <folder>` answers for the hook's repo.
GIT_REPO_VARIABLES = ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE")


def main_checkout_root(project: Path) -> Path:
    """The main checkout of a linked worktree. Outside git, the folder itself."""
    env = {k: v for k, v in os.environ.items() if k not in GIT_REPO_VARIABLES}
    try:
        common = subprocess.run(["git", "-C", str(project), "rev-parse", "--git-common-dir"],
                                capture_output=True, text=True, check=True, env=env).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return project
    path = Path(common)
    if not path.is_absolute():
        path = project / path
    path = path.resolve()
    return path.parent if path.name == ".git" else project


def canonical_script() -> Optional[Path]:
    env = os.environ.get("DEMIURGE_AGENT_SKILLS")
    roots = [Path(env)] if env else []
    roots += [main_checkout_root(REPO).parent / "agent-skills",
              Path.home() / "Documents" / "code" / "agent-skills"]
    scripts = (root / "scripts" / "sync_bundles.py" for root in roots)
    return next((s for s in scripts if s.is_file()), None)


def main(argv: Sequence[str]) -> int:
    script = canonical_script()
    if script is None:
        if "--apply" in argv:
            print("ERROR: no agent-skills checkout, so nothing can be applied. "
                  "Set DEMIURGE_AGENT_SKILLS.", file=sys.stderr)
            return 2
        print("NOTE: no agent-skills checkout; bundle check skipped.", file=sys.stderr)
        return 0
    return subprocess.call([sys.executable, str(script), "--project", str(REPO), *argv])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
