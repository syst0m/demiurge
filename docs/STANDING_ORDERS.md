# Standing orders: reference

The short form lives in [AGENTS.md](../AGENTS.md). This page explains how each order is enforced
and how to wire it into a machine.

## Order 1: GitHub minutes gate

[`scripts/gh_minutes_gate.py`](../scripts/gh_minutes_gate.py) answers one question: can GitHub
Actions run for this repo right now?

```bash
python scripts/gh_minutes_gate.py --status            # GITHUB or LOCAL, with the reason
python scripts/gh_minutes_gate.py --status --refresh  # skip the 15-minute cache
GH_MINUTES_MODE=local python scripts/gh_minutes_gate.py --status   # manual override
```

Evidence, in order: the `GH_MINUTES_MODE` override, the cache, whether the repo is public (Actions
minutes are free there), the legacy quota endpoint, then the repo's recent Actions runs. A latest
run that failed with a billing annotation means `LOCAL`. A successful run in the last 48 hours
means `GITHUB`. The billing usage-summary endpoint needs the `user` token scope and reports no
remaining quota, so the gate does not call it. An undetermined state is `LOCAL`.

In `LOCAL` mode the hook blocks `gh pr create`, `gh pr merge`, `gh workflow run`, `gh run watch` and
`gh run rerun`, and raw `gh api` calls that write to a `pulls` endpoint or run a PR GraphQL mutation, with exit code 2 and prints the local flow. A commit message that quotes one of these commands is also blocked (a known false positive). Reads such as `gh pr view`, plus `git push`
and `gh release create`, stay open. A repo can name its local commands in `.agents/local-ci.json`
(`{"test": "...", "release": "..."}`); the block message prints them.

`--status` reports on the repository in the current directory. Run it inside the repository that your
command targets.

### Which repository the gate judges

The hook judges the repository that the blocked command targets.
[`scripts/gh_command_target.py`](../scripts/gh_command_target.py) reads it from the command.

| In the command | Target |
|---|---|
| `--repo` or `-R`, a pull request URL, or a `gh api repos/<owner>/<name>/...` path | that repository |
| a call that names none, with `GH_REPO` set in the hook's environment | the `GH_REPO` repository |
| a call that names none, after a leading `cd <directory>` (or `Set-Location`) | the repository in that directory |
| a call that names none, with no leading `cd` | the repository in the command's directory |

The command's directory is the first of these that the harness sends: Antigravity `Cwd`, the first
Antigravity workspace path, Claude Code `cwd`. Without one, it is the gate's own directory. A leading
`cd` is joined to the next command by `&&`, `;` or a new line.

The gate blocks the command, in `GITHUB` mode too, when it cannot read the target or when two targets
differ. A leading `cd` into one repository with `--repo` for another counts as two targets. These
forms block:

- a shell variable or glob in a `cd` directory or a `--repo` value
- an unquoted variable in a `gh` call, or any variable as the `gh pr merge` argument
- a later directory change, `source`, `eval` or `iex`, or a background `&` after a leading `cd`
- `GH_REPO`, `GH_HOST` or `GIT_DIR` set in the command, `gh repo set-default`, or a `git remote` change
- a nested shell or wrapper that carries its own target, and any call run by `xargs` or `ssh`
- a variable or substitution as the command (in PowerShell, only when it has arguments)
- a pipe into a shell that gets no `-c` or `-Command` script
- a variable or substitution in a shell script: after `-c` or `-Command`, in a here-string, or in an
  unquoted heredoc
- a `gh api graphql` pull request mutation, or a repository on a host other than github.com
- a hook payload that the gate cannot read

Commit messages, `--title` and `--body` text, and text that `cat` or `echo` prints (without a pipe) do
not count as targets. A script file or a shell function from your profile is invisible to the gate.
Other text that a command builds at run time can also hide a target, as in `timeout 5 $x` or
`python -c "$x"`.
With `--command` (OpenCode) on Windows, the gate reads PowerShell paths, so a `/c/...` path blocks.
`GH_MINUTES_MODE` skips the target check.

### Wiring the hook (user level, once per machine)

The gate reads the hook payload on stdin, so the same command serves every harness.

Claude Code, in `~/.claude/settings.json`:

```json
{ "hooks": { "PreToolUse": [ { "matcher": "Bash", "hooks": [
  { "type": "command", "command": "python <demiurge-checkout>/scripts/gh_minutes_gate.py --hook" }
] } ] } }
```

Antigravity CLI and IDE, in `~/.gemini/config/hooks.json`:

```json
{ "gh-minutes-gate": { "PreToolUse": [ { "matcher": "run_command", "hooks": [
  { "type": "command", "command": "python <demiurge-checkout>/scripts/gh_minutes_gate.py --hook", "timeout": 30 }
] } ] } }
```

OpenCode, as `~/.config/opencode/plugins/gh-minutes-gate.js`: see
[`docs/standing-orders/opencode-gh-minutes-gate.js`](standing-orders/opencode-gh-minutes-gate.js).

Marcus never writes the two user-level hook files itself (SPEC section 6.1). Merge the snippets by hand.

## Order 2: harness parity

| Harness | Skill library | Project directory |
|---|---|---|
| Claude Code | `~/.claude/skills` | `.claude/skills` |
| Antigravity | `~/.gemini/config/skills` | `.agents/skills` |
| OpenCode | `~/.config/opencode/skills` | `.opencode/skills` |

- `install_skill.py --harness all` links the skill into all three project directories. OpenCode
  hooks are JavaScript plugins that the installer does not generate, so it installs the link and
  prints a note.
- `sync-skills.sh` deploys to each library whose harness home exists, and refuses the whole deploy
  when any target holds uncommitted work.
- Plugins are used only where the harness supports them and they are installed there. Claude
  Code, Hermes and Antigravity each have a build of some plugins (`agent-skills/plugins/registry.json`).
  A skill that an installed plugin provides is not also deployed as a standalone copy, so it is not
  listed twice. A plugin that is supported but not installed falls back to the standalone skills.
  Run `python scripts/plugin_registry.py status --harness <name> --profile <file>` to see which.
  Sync never installs plugin code.
- `check_harness_parity.py` fails on a missing or stale copy. It runs on `pre-push`.
