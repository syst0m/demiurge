#!/usr/bin/env python3
"""Decide whether GitHub Actions can run for this repo, and block PR/CI actions when it cannot.

Modes:
  GITHUB  Actions can run (or the repo is public). GitHub PRs and workflows are preferred.
  LOCAL   Actions minutes are exhausted, or cannot be shown to exist. Use local test, merge, tag and
          release. PR and workflow commands are blocked.

An undetermined state is LOCAL: failing open is how agents end up opening a PR that never runs.

A blocked command is judged on the repository it targets (gh_command_target.py). A command whose
target cannot be read, or that names two repositories, is blocked.

Usage:
  gh_minutes_gate.py --status [--refresh] [--json]
  gh_minutes_gate.py --hook                  # hook JSON on stdin; exit 2 blocks (Claude Code, Antigravity)
  gh_minutes_gate.py --command "<shell cmd>" # same decision for one command (OpenCode plugin)

Evidence order: GH_MINUTES_MODE override, 15-minute cache, public repo, the legacy quota endpoint,
then the repo's own recent Actions runs (billing-failure annotation means LOCAL, a recent success
means GITHUB). The billing usage-summary endpoint needs the `user` token scope and reports no
remaining quota, so it is not used.
"""
from __future__ import annotations

import argparse
import calendar
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import gh_command_target

CACHE_TTL_SECONDS = 15 * 60
GH_TIMEOUT_SECONDS = 15
RECENT_SUCCESS_SECONDS = 48 * 3600
MODES = ("github", "local")

GH = r"\bgh(?:\.exe)?\b"
BLOCKED = (
    re.compile(rf"{GH}.*?\bpr\b.*?\b(create|merge)\b", re.I),
    re.compile(rf"{GH}.*?\bworkflow\b.*?\brun\b", re.I),
    re.compile(rf"{GH}.*?\brun\b.*?\b(watch|rerun)\b", re.I),
    # Raw API calls that open or merge a PR, e.g. gh api repos/o/r/pulls -f title=x.
    re.compile(rf"{GH}(?=.*\bapi\b)(?=.*\bpulls\b).*?(?:\s-[fF]\s|\s--(?:field|raw-field|input)[\s=]"
               rf"|\s-X\s*(?:POST|PUT|PATCH)\b|\s--method[\s=]+(?:POST|PUT|PATCH)\b)", re.I),
    re.compile(rf"{GH}(?=.*\bgraphql\b).*(?:createPullRequest|mergePullRequest)", re.I),
)
BILLING_TEXT = re.compile(r"payments have failed|spending limit|minutes? (have been )?(used|exhausted)", re.I)

LOCAL_GUIDANCE = (
    "GitHub Actions minutes are unavailable ({reason}). Do not open PRs or rely on GitHub Actions.\n"
    "Use the local flow instead: run the repo's local checks, merge locally "
    "(git checkout main && git merge --no-ff <branch>), tag locally (git tag vX.Y.Z), and run the "
    "local release/deploy script.\n"
    "{repo_flow}"
    "Re-check with: python {script} --status --refresh. Override with GH_MINUTES_MODE=github|local."
)

TARGET_GUIDANCE = (
    "The GitHub minutes gate cannot judge this command ({reason}). It fails closed.\n"
    "Target one repository in a form the gate can read: start with `cd <literal directory> &&`, or pass\n"
    "`--repo owner/name` to each gh call. Keep shell variables, nested shells and a later `cd` out of\n"
    "that command."
)


def cache_path() -> Path:
    base = os.environ.get("GH_MINUTES_CACHE_DIR")
    root = Path(base) if base else Path.home() / ".cache" / "gh-minutes"
    return root / "state.json"


def run_gh(args: List[str], timeout: int = GH_TIMEOUT_SECONDS, cwd: Optional[Path | str] = None) -> Optional[Any]:
    """Run gh and return parsed JSON, or None on any failure, timeout or non-JSON output."""
    try:
        proc = subprocess.run(["gh", *args], capture_output=True, text=True, timeout=timeout, cwd=str(cwd) if cwd else None)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if proc.returncode != 0:
        return None
    try:
        return json.loads(proc.stdout)
    except ValueError:
        return None


def read_cache(key: str, now: float) -> Optional[Dict[str, Any]]:
    try:
        data = json.loads(cache_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    entry = data.get(key)
    if isinstance(entry, dict) and now - float(entry.get("at", 0)) < CACHE_TTL_SECONDS \
            and entry.get("mode") in MODES:
        return entry
    return None


def write_cache(key: str, mode: str, reason: str, now: float) -> None:
    path = cache_path()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    data[key] = {"mode": mode, "reason": reason, "at": now}
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        # Write beside the file, then rename, so a concurrent reader never sees half a file.
        tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
        try:
            tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)
    except OSError:
        pass


def quota_signal(owner: str, cwd: Optional[Path | str] = None) -> Optional[Tuple[str, str]]:
    """Legacy quota endpoint: authoritative when it answers, absent for many accounts."""
    for path in (f"/users/{owner}/settings/billing/actions", f"/orgs/{owner}/settings/billing/actions"):
        data = run_gh(["api", path], cwd=cwd)
        if isinstance(data, dict) and "included_minutes" in data and "total_minutes_used" in data:
            left = float(data["included_minutes"]) - float(data["total_minutes_used"])
            if left <= 0:
                return "local", "quota endpoint reports 0 included minutes left"
            return "github", f"quota endpoint reports {left:.0f} minutes left"
    return None


def run_evidence(repo: str, cwd: Optional[Path | str] = None) -> Optional[Tuple[str, str]]:
    runs = run_gh(["run", "list", "--repo", repo, "--limit", "3",
                  "--json", "databaseId,conclusion,createdAt"], cwd=cwd)
    if not isinstance(runs, list) or not runs:
        return None
    latest = runs[0]
    if latest.get("conclusion") == "failure":
        jobs = run_gh(["api", f"repos/{repo}/actions/runs/{latest['databaseId']}/jobs"], cwd=cwd)
        for job in (jobs or {}).get("jobs", []):
            notes = run_gh(["api", f"repos/{repo}/check-runs/{job['id']}/annotations"], cwd=cwd) or []
            if any(BILLING_TEXT.search(str(n.get("message", ""))) for n in notes):
                return "local", "latest Actions run failed with a billing annotation"
    for item in runs:
        if item.get("conclusion") == "success":
            stamp = item.get("createdAt", "")
            try:
                age = time.time() - calendar.timegm(time.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ"))
            except ValueError:
                continue
            if age < RECENT_SUCCESS_SECONDS:
                return "github", "an Actions run succeeded in the last 48 hours"
    return None


def override() -> str:
    """The GH_MINUTES_MODE value when it names a mode, else an empty string."""
    forced = os.environ.get("GH_MINUTES_MODE", "").strip().lower()
    return forced if forced in MODES else ""


def repo_view(repo: Optional[str] = None, cwd: Optional[Path | str] = None) -> Optional[Dict[str, Any]]:
    """gh's view of the named repository, or of the repository in `cwd`."""
    info = run_gh(["repo", "view", *([repo] if repo else []), "--json", "nameWithOwner,isPrivate"], cwd=cwd)
    return info if isinstance(info, dict) and "nameWithOwner" in info else None


def detect(refresh: bool = False, now: Optional[float] = None, cwd: Optional[Path | str] = None,
           info: Optional[Dict[str, Any]] = None) -> Dict[str, str]:
    now = time.time() if now is None else now
    if override():
        return {"mode": override(), "reason": "GH_MINUTES_MODE override", "source": "env"}
    info = info or repo_view(cwd=cwd)
    if info is None:
        return {"mode": "local", "reason": "no GitHub repo or gh unavailable (fail closed)", "source": "default"}
    repo = info["nameWithOwner"]
    if not refresh:
        hit = read_cache(repo, now)
        if hit:
            return {"mode": hit["mode"], "reason": hit["reason"], "source": "cache"}
    if info.get("isPrivate") is False:
        found: Optional[Tuple[str, str]] = ("github", "public repo: Actions minutes are free")
    else:
        found = quota_signal(repo.split("/")[0], cwd=cwd) or run_evidence(repo, cwd=cwd)
    mode, reason = found or ("local", "could not confirm minutes (fail closed)")
    write_cache(repo, mode, reason, now)
    return {"mode": mode, "reason": reason, "source": "live"}


def blocked_command(command: str) -> bool:
    if not command:
        return False
    # Delete quote marks, as the shell does: `gh pr cre""ate` runs create, and `bash -c "gh pr create"` must match.
    # shortcut: a commit message that names a blocked command is blocked too, in LOCAL mode only; match quoted text only in shell-argument position to lift this.
    command = command.replace('"', "").replace("'", "")
    for part in re.split(r"&&|\|\||[;\n|]", command):
        if any(p.search(part) for p in BLOCKED):
            return True
    return False


def command_from_hook(payload: Dict[str, Any]) -> str:
    tool_call = payload.get("toolCall") or {}
    args = tool_call.get("args") or payload.get("tool_input") or payload.get("toolInput") or payload.get("args") or {}
    if isinstance(args, str):
        return args
    if isinstance(args, dict):
        for key in ("CommandLine", "commandLine", "command", "cmd"):
            val = args.get(key)
            if isinstance(val, str):
                return val
    return ""


def repo_flow(cwd: Optional[Path | str] = None) -> str:
    try:
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True,
                             timeout=5, cwd=str(cwd) if cwd else None).stdout.strip()
        spec = json.loads((Path(top) / ".agents" / "local-ci.json").read_text(encoding="utf-8"))
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return ""
    lines = [f"  {k}: {v}" for k, v in spec.items() if isinstance(v, str)]
    return "This repo's local flow (.agents/local-ci.json):\n" + "\n".join(lines) + "\n" if lines else ""


def target_state(command: str, cwd: Optional[str], posix: bool) -> Tuple[Dict[str, str], str]:
    """The state of the one repository the command targets, and that repository's local flow text."""
    repos, directory, moved = gh_command_target.targets(command, cwd, posix, blocked_command)
    in_directory = None in repos
    found: Dict[str, Dict[str, Any]] = {}
    for repo in dict.fromkeys(repos):
        info = repo_view(repo, cwd=directory)
        if info is None:
            reason = f"{repo or directory or os.getcwd()}: no GitHub repo or gh unavailable (fail closed)"
            return {"mode": "local", "reason": reason}, ""
        found[info["nameWithOwner"].lower()] = info
        if len(found) > 1:
            break  # Each further lookup costs hook time, and a hook that times out allows the command.
    # gh ignores the directory when a call names its repository. A `cd` into another one still disagrees.
    if moved and not in_directory and len(found) == 1:
        info = repo_view(cwd=directory)
        if info:
            found.setdefault(info["nameWithOwner"].lower(), info)
    if len(found) > 1:
        raise gh_command_target.Unreadable(f"the targets disagree: {', '.join(sorted(found))}")
    info = next(iter(found.values()))
    state = detect(cwd=directory, info=info)
    state["reason"] = f"{info['nameWithOwner']}: {state['reason']}"
    flow = repo_flow(cwd=directory) if state["mode"] == "local" and (moved or in_directory) else ""
    return state, flow


def decide(command: str, cwd: Optional[str] = None, posix: bool = os.name != "nt",
           readable: bool = True) -> Tuple[int, str]:
    """Return (exit_code, message). Only blocked commands cost a gh call.

    `posix` says that a POSIX shell reads the command. `readable` is False for a broken hook payload.
    """
    if not command or not blocked_command(command):
        return 0, ""
    try:
        if override():
            state = detect()
            flow = repo_flow(cwd=cwd) if state["mode"] == "local" else ""
        elif not readable:
            raise gh_command_target.Unreadable("the hook payload is not readable")
        else:
            state, flow = target_state(command, cwd, posix)
    except Exception as exc:  # A crash blocks (exit 2, fail closed) so a broken gate never silently allows.
        return 2, TARGET_GUIDANCE.format(reason=str(exc) or type(exc).__name__)
    if state["mode"] == "github":
        return 0, ""
    return 2, LOCAL_GUIDANCE.format(reason=state["reason"], repo_flow=flow, script=Path(__file__).resolve())


def hook_context(payload: Dict[str, Any]) -> Tuple[Optional[str], bool]:
    """(directory the command starts in, whether a POSIX shell reads it).

    Antigravity sends the command's own `Cwd` and the workspace paths. Claude Code sends `cwd`.
    """
    args = (payload.get("toolCall") or {}).get("args")
    own = args.get("Cwd") if isinstance(args, dict) else None
    workspaces = payload.get("workspacePaths") or [None]
    cwd = own or workspaces[0] or payload.get("cwd")
    return cwd, payload.get("tool_name") == "Bash" or os.name != "nt"


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--status", action="store_true")
    parser.add_argument("--hook", action="store_true")
    parser.add_argument("--command")
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if args.status:
        state = detect(refresh=args.refresh)
        print(json.dumps(state) if args.json else f"{state['mode'].upper()}: {state['reason']} [{state['source']}]")
        return 0
    command = args.command if args.command is not None else ""
    is_antigravity = False
    context: Dict[str, Any] = {}
    if args.hook:
        try:
            if hasattr(sys.stdin, "buffer"):
                raw = sys.stdin.buffer.read().decode("utf-8-sig", "replace")
            else:
                raw = sys.stdin.read().lstrip("\ufeff")
            payload = json.loads(raw or "{}")
            if not isinstance(payload, dict):
                raise ValueError("hook payload is not a JSON object")
            is_antigravity = bool(payload.get("toolCall") or payload.get("conversationId"))
            command = command_from_hook(payload)
            context["cwd"], context["posix"] = hook_context(payload)
        except ValueError:
            # Unreadable payload: check the raw text, so a changed hook format cannot switch the gate off.
            command, context = raw, {"readable": False}
    code, message = decide(command, **context)
    if is_antigravity:
        if code != 0:
            print(json.dumps({"decision": "deny", "reason": message}))
        else:
            print(json.dumps({"decision": "allow"}))
        return 0
    if message:
        print(message, file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())
