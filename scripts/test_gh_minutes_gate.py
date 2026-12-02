#!/usr/bin/env python3
"""Tests for gh_minutes_gate.py. gh is stubbed; no network."""
import io
import json
import os
import sys
import tempfile
import time
import unittest
from contextlib import chdir, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gh_minutes_gate as gate  # noqa: E402


def iso(offset_seconds: float) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - offset_seconds))


def fake_gh(routes):
    """routes: list of (substring-of-args, response). First match wins; no match is None."""
    def run(args, timeout=0, cwd=None):
        joined = " ".join(args)
        for needle, response in routes:
            if needle in joined:
                return response
        return None
    return run


PRIVATE = ("repo view", {"nameWithOwner": "o/r", "isPrivate": True})
PUBLIC = ("repo view", {"nameWithOwner": "o/r", "isPrivate": False})


class GateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = mock.patch.dict(os.environ, {"GH_MINUTES_CACHE_DIR": self.tmp.name}, clear=False)
        self.env.start()
        os.environ.pop("GH_MINUTES_MODE", None)

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def detect(self, routes, **kw):
        with mock.patch.object(gate, "run_gh", fake_gh(routes)):
            return gate.detect(**kw)

    def test_override_wins_without_calling_gh(self):
        with mock.patch.dict(os.environ, {"GH_MINUTES_MODE": "local"}):
            with mock.patch.object(gate, "run_gh", side_effect=AssertionError("gh called")):
                self.assertEqual(gate.detect()["mode"], "local")

    def test_gh_unavailable_fails_closed(self):
        self.assertEqual(self.detect([])["mode"], "local")

    def test_public_repo_is_github(self):
        self.assertEqual(self.detect([PUBLIC])["mode"], "github")

    def test_quota_endpoint_zero_left_is_local(self):
        r = self.detect([PRIVATE, ("settings/billing/actions", {"included_minutes": 2000, "total_minutes_used": 2000})])
        self.assertEqual(r["mode"], "local")

    def test_quota_endpoint_minutes_left_is_github(self):
        r = self.detect([PRIVATE, ("settings/billing/actions", {"included_minutes": 2000, "total_minutes_used": 5})])
        self.assertEqual(r["mode"], "github")

    def test_billing_annotation_is_local(self):
        r = self.detect([PRIVATE,
                         ("run list", [{"databaseId": 7, "conclusion": "failure", "createdAt": iso(60)}]),
                         ("actions/runs/7/jobs", {"jobs": [{"id": 99}]}),
                         ("check-runs/99/annotations",
                          [{"message": "The job was not started because recent account payments have failed"}])])
        self.assertEqual(r["mode"], "local")
        self.assertIn("billing", r["reason"])

    def test_recent_success_is_github(self):
        r = self.detect([PRIVATE, ("run list", [{"databaseId": 7, "conclusion": "success", "createdAt": iso(3600)}])])
        self.assertEqual(r["mode"], "github")

    def test_old_success_only_is_local(self):
        r = self.detect([PRIVATE, ("run list", [{"databaseId": 7, "conclusion": "success",
                                                 "createdAt": iso(10 * 86400)}])])
        self.assertEqual(r["mode"], "local")

    def test_ordinary_test_failure_is_not_billing(self):
        r = self.detect([PRIVATE,
                         ("run list", [{"databaseId": 7, "conclusion": "failure", "createdAt": iso(60)},
                                       {"databaseId": 6, "conclusion": "success", "createdAt": iso(7200)}]),
                         ("actions/runs/7/jobs", {"jobs": [{"id": 99}]}),
                         ("check-runs/99/annotations", [{"message": "Process completed with exit code 1."}])])
        self.assertEqual(r["mode"], "github")

    def test_cache_hit_then_expiry_then_refresh(self):
        now = 1_000_000.0
        first = self.detect([PRIVATE, ("run list", [{"databaseId": 1, "conclusion": "success",
                                                     "createdAt": iso(10)}])], now=now)
        self.assertEqual(first["source"], "live")
        hit = self.detect([PRIVATE], now=now + 60)
        self.assertEqual((hit["mode"], hit["source"]), ("github", "cache"))
        expired = self.detect([PRIVATE], now=now + gate.CACHE_TTL_SECONDS + 1)
        self.assertEqual((expired["mode"], expired["source"]), ("local", "live"))
        refreshed = self.detect([PRIVATE, ("run list", [{"databaseId": 1, "conclusion": "success",
                                                         "createdAt": iso(10)}])], now=now + 120, refresh=True)
        self.assertEqual(refreshed["source"], "live")

    def test_blocked_and_allowed_commands(self):
        for cmd in ("gh pr create --fill", "gh pr merge 3 --squash", "gh workflow run ci.yml",
                    "gh run watch 5", "git add . && gh pr create"):
            self.assertTrue(gate.blocked_command(cmd), cmd)
        for cmd in ("gh pr view 3", "gh pr list", "git push origin main", "git tag v1.0.0",
                    "gh release create v1", "npm test", "ls"):
            self.assertFalse(gate.blocked_command(cmd), cmd)

    def test_decide_blocks_in_local_and_allows_in_github(self):
        with mock.patch.dict(os.environ, {"GH_MINUTES_MODE": "local"}):
            code, msg = gate.decide("gh pr create")
            self.assertEqual(code, 2)
            self.assertIn("local flow", msg)
            self.assertEqual(gate.decide("npm test")[0], 0)
        with mock.patch.dict(os.environ, {"GH_MINUTES_MODE": "github"}):
            self.assertEqual(gate.decide("gh pr create")[0], 0)

    def test_unblocked_command_never_calls_gh(self):
        with mock.patch.object(gate, "run_gh", side_effect=AssertionError("gh called")):
            self.assertEqual(gate.decide("git status")[0], 0)

    def test_hook_payload_shapes(self):
        self.assertEqual(gate.command_from_hook({"tool_input": {"command": "gh pr create"}}), "gh pr create")
        self.assertEqual(gate.command_from_hook({"tool_input": {"CommandLine": "gh pr create"}}), "gh pr create")
        self.assertEqual(gate.command_from_hook({"toolCall": {"name": "run_command", "args": {"CommandLine": "gh pr create"}}}), "gh pr create")
        self.assertEqual(gate.command_from_hook({}), "")

    def test_blocked_command_matcher_coverage(self):
        self.assertTrue(gate.blocked_command("gh pr create"))
        self.assertTrue(gate.blocked_command("gh.exe pr create --fill"))
        self.assertTrue(gate.blocked_command("gh --repo o/r pr create"))
        self.assertTrue(gate.blocked_command("gh pr -R o/r merge 123 --auto --squash"))
        self.assertTrue(gate.blocked_command("gh workflow run ci.yml"))
        self.assertTrue(gate.blocked_command("gh run watch 456"))
        self.assertTrue(gate.blocked_command("gh run rerun 456"))
        self.assertFalse(gate.blocked_command("gh pr list"))
        self.assertFalse(gate.blocked_command("git status"))
        self.assertFalse(gate.blocked_command("gh pr list && echo create"))

    def test_quoted_forms_of_a_blocked_command_still_block(self):
        # Quote marks must not hide a command from the matcher.
        self.assertTrue(gate.blocked_command('bash -c "gh pr create --fill"'))
        self.assertTrue(gate.blocked_command('gh "pr" create --fill'))
        self.assertTrue(gate.blocked_command("sh -c 'gh workflow run ci.yml'"))
        self.assertTrue(gate.blocked_command('gh pr create --title "x" --body "y"'))
        self.assertTrue(gate.blocked_command('git status; gh pr create --fill'))
        # An unclosed quote fails closed: the text after it is still checked.
        self.assertTrue(gate.blocked_command('echo "oops; gh pr create --fill'))

    def test_quote_joined_words_still_block(self):
        # The shell joins adjacent quoted pieces: these run create and merge.
        self.assertTrue(gate.blocked_command('gh pr cre""ate --fill'))
        self.assertTrue(gate.blocked_command("gh pr mer''ge 1"))

    def test_raw_api_rules_match_the_named_methods_only(self):
        self.assertTrue(gate.blocked_command("gh api repos/o/r/pulls/1/merge -X PUT"))
        self.assertTrue(gate.blocked_command("gh api repos/o/r/pulls -XPOST -f title=x"))
        self.assertFalse(gate.blocked_command("gh api repos/o/r/pulls/1/merge -X GET"))
        self.assertTrue(gate.blocked_command('gh api graphql -f query="mutation{createPullRequest(input:{})}"'))

    def test_non_object_payload_checks_raw_text(self):
        with mock.patch.dict(os.environ, {"GH_MINUTES_MODE": "local"}):
            with mock.patch("sys.stdin", io.StringIO('"gh pr create"')), redirect_stderr(io.StringIO()):
                self.assertEqual(gate.main(["--hook"]), 2)
            for raw in ("[]", "null"):
                with mock.patch("sys.stdin", io.StringIO(raw)), redirect_stderr(io.StringIO()):
                    self.assertEqual(gate.main(["--hook"]), 0, raw)

    def test_commit_message_naming_a_command_is_a_known_false_positive(self):
        # shortcut: documented trade-off. Quote text is not exempt, so this blocks in LOCAL mode.
        self.assertTrue(gate.blocked_command('git commit -m "Deny gh pr create while quota is depleted"'))

    def test_raw_gh_api_pr_writes_are_blocked(self):
        self.assertTrue(gate.blocked_command("gh api repos/o/r/pulls -f title=x"))
        self.assertTrue(gate.blocked_command("gh api repos/o/r/pulls -F head=b"))
        self.assertTrue(gate.blocked_command("gh api repos/o/r/pulls/3/merge -X PUT"))
        self.assertTrue(gate.blocked_command("gh api --method POST repos/o/r/pulls"))
        self.assertFalse(gate.blocked_command("gh api repos/o/r/pulls"))
        self.assertFalse(gate.blocked_command("gh api repos/o/r/issues -f title=x"))

    def test_unreadable_hook_payload_checks_the_raw_text(self):
        with mock.patch.dict(os.environ, {"GH_MINUTES_MODE": "local"}):
            with mock.patch("sys.stdin", io.StringIO("{not json gh pr create")), redirect_stderr(io.StringIO()):
                self.assertEqual(gate.main(["--hook"]), 2)

    def test_write_cache_leaves_no_temp_file(self):
        gate.write_cache("o/r", "github", "test", 1.0)
        self.assertEqual(json.loads(gate.cache_path().read_text(encoding="utf-8"))["o/r"]["mode"], "github")
        self.assertEqual([p.name for p in gate.cache_path().parent.iterdir()], ["state.json"])

    def test_hook_antigravity_protocol(self):
        payload = json.dumps({
            "toolCall": {"name": "run_command", "args": {"CommandLine": "gh pr create --fill"}},
            "conversationId": "test-conv-id"
        })
        with mock.patch.dict(os.environ, {"GH_MINUTES_MODE": "local"}):
            with mock.patch("sys.stdin", io.StringIO(payload)), redirect_stdout(io.StringIO()) as out:
                code = gate.main(["--hook"])
                self.assertEqual(code, 0)
                data = json.loads(out.getvalue())
                self.assertEqual(data["decision"], "deny")
                self.assertIn("Do not open PRs", data["reason"])
        with mock.patch.dict(os.environ, {"GH_MINUTES_MODE": "github"}):
            with mock.patch("sys.stdin", io.StringIO(payload)), redirect_stdout(io.StringIO()) as out:
                code = gate.main(["--hook"])
                self.assertEqual(code, 0)
                data = json.loads(out.getvalue())
                self.assertEqual(data["decision"], "allow")

    def test_hook_round_trip_exit_codes(self):
        payload = json.dumps({"tool_input": {"command": "gh pr create --fill"}})
        with mock.patch.dict(os.environ, {"GH_MINUTES_MODE": "local"}):
            with mock.patch("sys.stdin", io.StringIO(payload)), redirect_stderr(io.StringIO()) as err:
                self.assertEqual(gate.main(["--hook"]), 2)
            self.assertIn("Do not open PRs", err.getvalue())
        with mock.patch.dict(os.environ, {"GH_MINUTES_MODE": "github"}):
            with mock.patch("sys.stdin", io.StringIO(payload)):
                self.assertEqual(gate.main(["--hook"]), 0)
        with mock.patch("sys.stdin", io.StringIO("not json")):
            self.assertEqual(gate.main(["--hook"]), 0)

    def test_status_json(self):
        with mock.patch.dict(os.environ, {"GH_MINUTES_MODE": "local"}), redirect_stdout(io.StringIO()) as out:
            self.assertEqual(gate.main(["--status", "--json"]), 0)
        self.assertEqual(json.loads(out.getvalue())["mode"], "local")


class StubRepos:
    """gh stub: `repo view` answers for the named repo, else for the directory it runs in.

    A repo whose name ends in `priv` is private with no Actions evidence (LOCAL). Others are public (GITHUB).
    """

    def __init__(self, dirs):
        self.dirs = {path.resolve(): name for path, name in dirs.items()}

    def __call__(self, args, timeout=0, cwd=None):
        if args[:2] != ["repo", "view"]:
            return None
        if args[2].startswith("--"):
            name = self.dirs.get(Path(cwd or os.getcwd()).resolve())
        else:
            name = "/".join(args[2].rstrip("/").split("/")[-2:]).lower()
        if name is None:
            return None
        return {"nameWithOwner": name, "isPrivate": name.endswith("priv")}


class TargetRepoTest(unittest.TestCase):
    """The gate judges the repository that the command targets. No GH_MINUTES_MODE here: detect() runs."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.pub, self.priv, self.plain = (self.root / n for n in ("pub", "priv", "plain"))
        for path in (self.pub, self.priv, self.plain):
            path.mkdir()
        env = mock.patch.dict(os.environ, {"GH_MINUTES_CACHE_DIR": str(self.root / "cache")})
        env.start()
        self.addCleanup(env.stop)
        for name in ("GH_MINUTES_MODE", "GH_REPO", "CDPATH"):
            os.environ.pop(name, None)
        stub = mock.patch.object(gate, "run_gh", StubRepos({self.pub: "o/pub", self.priv: "o/priv"}))
        stub.start()
        self.addCleanup(stub.stop)

    def run_hook(self, raw, process_dir):
        out, err = io.StringIO(), io.StringIO()
        with chdir(process_dir), mock.patch("sys.stdin", io.StringIO(raw)), redirect_stdout(out), redirect_stderr(err):
            code = gate.main(["--hook"])
        return code, out.getvalue(), err.getvalue()

    def claude(self, command, session, process_dir=None, tool="Bash"):
        """Claude Code: the hook process and the payload `cwd` are both the session folder."""
        payload = {"tool_name": tool, "cwd": str(session), "tool_input": {"command": command}}
        code, _, err = self.run_hook(json.dumps(payload), process_dir or session)
        return code, err

    def antigravity(self, command, workspace, cwd=None):
        args = {"CommandLine": command, **({"Cwd": str(cwd)} if cwd else {})}
        payload = {"toolCall": {"name": "run_command", "args": args}, "conversationId": "c",
                   "workspacePaths": [str(workspace)]}
        _, out, _ = self.run_hook(json.dumps(payload), self.plain)
        return json.loads(out)

    def assert_all(self, expected, session, commands):
        for command in commands:
            with self.subTest(command=command[:120]):
                code, err = self.claude(command, session)
                self.assertEqual(code, expected, err)

    def test_leading_cd_into_a_public_repo_allows_from_a_session_with_no_repo(self):
        self.assert_all(0, self.plain, [f'cd "{self.pub.as_posix()}" && gh pr create --repo o/pub --fill'])

    def test_leading_cd_into_a_private_repo_blocks_from_a_public_session(self):
        code, err = self.claude(f'cd "{self.priv.as_posix()}" && gh pr create --fill', self.pub)
        self.assertEqual(code, 2)
        self.assertIn("o/priv", err)

    def test_relative_and_chained_cd(self):
        self.assert_all(0, self.root, ["cd pub\ngh pr create", "cd plain && cd ../pub; gh pr create"])
        self.assert_all(2, self.pub, ["cd ../priv && gh pr create", "cd ../plain; cd ../priv\ngh pr merge 1"])

    def test_repo_flag_names_a_private_target(self):
        self.assert_all(2, self.pub, [
            "gh pr create --repo o/priv", "gh pr create --repo=o/priv", "gh pr create -R o/priv",
            "gh pr create -Ro/priv", "gh pr create -R=o/priv", "gh -R o/priv pr create",
            'gh pr create --repo "o/priv"', "gh pr create --fill \\\n  --repo o/priv",
            "url=$(gh pr create -R o/priv)", "(gh pr create -R o/priv)",
            "gh pr merge 3 -R https://github.com/o/priv", "gh workflow run ci.yml -R o/priv",
            "gh run rerun 5 -R github.com/o/priv",
        ])

    def test_repo_flag_names_a_public_target(self):
        self.assert_all(0, self.plain, [
            "gh pr create --repo o/pub", "gh -R o/pub pr create", "gh pr create --fill \\\n  --repo o/pub",
            'url=$(gh pr create -R o/pub --fill) && echo "$url"',
            "gh pr create -R o/pub && gh pr merge 1 -R O/PUB",
        ])

    def test_pr_url_and_api_path_name_the_target(self):
        self.assert_all(2, self.pub, [
            "gh pr merge https://github.com/o/priv/pull/3",
            "gh api repos/o/priv/pulls -f title=x",
            "gh api -X PUT /repos/o/priv/pulls/3/merge",
        ])
        self.assert_all(0, self.plain, [
            "gh pr merge https://github.com/o/pub/pull/3",
            "gh api repos/o/pub/pulls -f title=x",
        ])

    def test_api_placeholders_resolve_from_the_command_directory(self):
        command = "gh api repos/{owner}/{repo}/pulls -f title=x"
        self.assert_all(0, self.plain, [f'cd "{self.pub.as_posix()}" && {command}'])
        self.assert_all(2, self.pub, [f'cd "{self.priv.as_posix()}" && {command}'])

    def test_gh_repo_in_the_environment_is_the_target(self):
        with mock.patch.dict(os.environ, {"GH_REPO": "o/priv"}):
            self.assert_all(2, self.pub, ["gh pr create"])
        with mock.patch.dict(os.environ, {"GH_REPO": "o/pub"}):
            self.assert_all(0, self.plain, ["gh pr create"])

    def test_targets_that_disagree_block(self):
        for command in ("gh pr create -R o/pub && gh pr merge 1 -R o/pub2",
                        f'cd "{self.priv.as_posix()}" && gh pr create -R o/pub',
                        "gh pr create -R o/pub -R o/pub2",
                        "gh pr merge https://github.com/o/pub2/pull/1 -R o/pub",
                        "gh pr merge 1 -R o/pub2 && gh pr create",
                        "gh pr create -R o/pub2 && timeout 9 gh pr merge 1"):
            with self.subTest(command=command):
                code, err = self.claude(command, self.pub)
                self.assertEqual(code, 2)
                self.assertIn("disagree", err)

    def test_a_target_the_gate_cannot_read_blocks(self):
        priv = self.priv.as_posix()
        self.assert_all(2, self.pub, [
            'cd "$WT" && gh pr create', "cd missing-dir; gh pr create", "cd - && gh pr create",
            "cd && gh pr create", f'pushd "{priv}" && gh pr create', f'(cd "{priv}" && gh pr create)',
            f'echo hi; cd "{priv}" && gh pr create', f'cd "{priv}" | gh pr create',
            f'cd "{priv}" || gh pr create', f'cd "{priv}" & gh pr create',
            f'if true; then cd "{priv}"; fi; gh pr create', "source ./env.sh && gh pr create",
            "GH_REPO=o/priv gh pr create", "export GH_REPO=o/priv; gh pr create",
            'export "GH_REPO=o/priv"; gh pr create', "GIT_DIR=x gh pr create",
            "gh repo set-default o/priv && gh pr create", "git remote set-url origin u && gh pr create",
            'gh pr create -R "$REPO"', "gh pr create $FLAGS", 'gh pr merge "$PR_URL"',
            "gh pr create -dR o/priv", "gh pr create -R ghe.example.com/o/pub", "gh pr create --repo",
            'gh api graphql -f query="mutation{createPullRequest(input:{})}"',
            'gh api "repos/$R/pulls" -f title=x',
            f'bash -c "cd \'{priv}\' && gh pr create"', 'bash -c "gh pr create -R o/priv"',
            f'env -C "{priv}" gh pr create', "timeout 9 gh pr create -R o/priv",
            'echo "gh pr create -R o/priv" | bash', f'bash <<\'EOF\'\ncd "{priv}"\ngh pr create\nEOF',
            'gh pr create --title "unclosed', "gh pr create " + "$(" * 3000 + ")" * 3000,
        ])

    def test_a_cd_that_may_not_reach_the_call_blocks(self):
        pub, priv = self.pub.as_posix(), self.priv.as_posix()
        self.assert_all(2, self.priv, [
            f'cd "{pub}" && echo x & gh pr create',  # the whole `cd && echo` runs in a background subshell
        ])
        self.assert_all(2, self.pub, [
            f'go() {{ cd "{priv}"; }}; go; gh pr create', f'iex "cd {priv}"; gh pr create',
        ])

    def test_a_call_run_through_another_program_blocks_when_its_target_is_open(self):
        self.assert_all(2, self.pub, [
            "gh pr list --json url -q .[].url | xargs -n1 gh pr merge",
            "ssh host gh pr create", "wsl gh pr create",
            'timeout 9 gh pr merge "$URL"', "timeout 9 gh pr create $(cat flags)",
            'CMD="gh pr create -R o/priv"; $CMD',
        ])

    def test_text_that_runs_as_a_command_from_an_expansion_blocks(self):
        self.assert_all(2, self.pub, [
            '$(echo "gh pr create -R o/priv")', 'x=$(echo "gh pr create -R o/priv"); $x',
        ])

    def test_text_that_a_group_pipes_into_a_shell_blocks(self):
        echo = 'echo "gh pr create -R o/priv"'
        self.assert_all(2, self.pub, [
            f"{{ {echo}; }} | bash", f"for n in 1; do {echo}; done | sh", f"{{ {echo}; }} |\nbash -s",
            f"{{ {echo}; }} | pwsh -NoProfile -Command -",
        ])

    def test_a_pipe_into_a_shell_that_has_its_own_script_does_not_block(self):
        self.assert_all(0, self.pub, [
            "printf x | bash -c 'cat' && gh pr create", "false || bash notes.sh; gh pr create",
        ])

    def test_a_shell_script_that_holds_an_expansion_blocks(self):
        hide = 'x=$(echo "gh pr create -R o/priv"); '
        self.assert_all(2, self.pub, [hide + form for form in (
            'bash -c "$x"', 'bash -lc "$x"', 'bash -Ec "$x"', 'bash -c -- "$x"',
            'bash <<< "$x"', 'bash <<<"$x"', "bash <<EOF\n$x\nEOF", "sh <<-EOF\n\t$x\n\tEOF",
            "bash <<EOF\n`cat script`\nEOF",
            'timeout 5 bash -c "$x"', 'env sh -c "$x"', 'wsl -e bash -c "$x"',
            'pwsh -C "$x"', 'pwsh -Comm "$x"', 'cmd /c "$x"',
        )])

    def test_a_shell_script_that_holds_an_expansion_blocks_with_pipefail(self):
        hide = 'x=$(echo "gh pr create -R o/priv"); '
        pipefail = "set -o pipefail\n"
        self.assert_all(2, self.pub, [pipefail + hide + form for form in (
            'bash -c "$x"', 'bash -lc "$x"', 'bash -Ec "$x"', 'bash -c -- "$x"',
            'bash <<< "$x"', 'bash <<<"$x"', "bash <<EOF\n$x\nEOF", "sh <<-EOF\n\t$x\n\tEOF",
            "bash <<EOF\n`cat script`\nEOF",
            'timeout 5 bash -c "$x"', 'env sh -c "$x"', 'wsl -e bash -c "$x"',
            'pwsh -C "$x"', 'pwsh -Comm "$x"', 'cmd /c "$x"',
        )])

    def test_a_shell_script_with_no_expansion_does_not_block(self):
        self.assert_all(0, self.pub, [
            'bash -c \'echo "$HOME"\' > "$LOG" && gh pr create',
            "bash <<'EOF'\necho \"$HOME\"\nEOF\ngh pr create",
            "bash <<\\EOF\necho $HOME\nEOF\ngh pr create",
            "bash <<EOF\necho costs 5$\nEOF\ngh pr create",
            "bash <<< 'a$b' && gh pr create",
            "cat <<EOF\n$HOME\nEOF\ngh pr create",
            'bash "$HOME/notes.sh" && gh pr create',
        ])

    @unittest.skipUnless(os.name == "nt", "without a Bash tool name, only Windows reads a non-POSIX shell")
    def test_powershell_prints_a_lone_variable(self):
        command = "$url = gh pr create --fill\n$url"
        self.assertEqual(self.antigravity(command, self.pub)["decision"], "allow")

    def test_spaced_backslash_continuation_is_read_without_a_posix_shell(self):
        decision = self.antigravity("gh pr create --fill \\\n  --repo o/priv", self.pub)["decision"]
        self.assertEqual(decision, "deny")

    @unittest.skipUnless(os.name == "nt", "without a Bash tool name, only Windows reads a non-POSIX shell")
    def test_a_path_ending_in_a_backslash_does_not_hide_the_next_line(self):
        command = f'echo C:\\x\\\ncd "{self.priv}"; gh pr create'
        self.assertEqual(self.antigravity(command, self.pub)["decision"], "deny")

    def test_quoted_merge_values_do_not_count_as_a_pull_request_argument(self):
        self.assert_all(0, self.plain, [
            'gh pr merge 3 -R o/pub --match-head-commit "$SHA" --author-email "$MAIL"',
        ])

    def test_disagreement_stops_before_more_gh_calls(self):
        stub = mock.Mock(wraps=gate.run_gh)
        with mock.patch.object(gate, "run_gh", stub):
            self.claude(" && ".join(f"gh pr merge 1 -R o/r{n}" for n in range(9)), self.pub)
        self.assertEqual(stub.call_count, 2)

    def test_text_that_only_mentions_a_target_does_not_count(self):
        cd = f'cd "{self.pub.as_posix()}" && '
        body = ('"$(cat <<\'EOF\'\n- don\'t cd away or pass --repo o/priv\n'
                'gh pr merge https://github.com/o/priv/pull/1\nEOF\n)"')
        self.assert_all(0, self.plain, [
            cd + f'git push -u origin b && gh pr create --title "follow cd" --body {body}',
            cd + 'git commit -m "gh pr create: follow cd and --repo" && gh pr create --fill',
            cd + "gh pr create --fill # -R o/priv",
            cd + 'gh pr create --body "--repo=o/priv" --title x',
            cd + 'gh pr create --head "$(git branch --show-current)"',
            cd + "gh pr create --head $(git branch --show-current)",
            "# open the PR\n" + cd + "gh pr create --fill 2>&1 | tail -3",
        ])

    def test_payload_cwd_is_the_command_directory(self):
        code, err = self.claude("gh pr create", self.priv, process_dir=self.plain)
        self.assertEqual(code, 2)
        self.assertIn("o/priv", err)
        self.assertEqual(self.claude("gh pr create", self.pub, process_dir=self.plain)[0], 0)

    def test_block_message_reads_the_local_flow_of_the_target(self):
        with mock.patch.object(gate, "repo_flow", return_value="") as flow:
            self.claude(f'cd "{self.priv.as_posix()}" && gh pr create', self.pub)
        self.assertTrue(flow.called)
        self.assertEqual(Path(flow.call_args.kwargs["cwd"]), self.priv)

    def test_unreadable_payload_blocks_without_an_override(self):
        self.assertEqual(self.run_hook("{not json gh pr create", self.pub)[0], 2)

    @unittest.skipUnless(os.name == "nt", "Git Bash drive paths exist on Windows only")
    def test_git_bash_drive_path(self):
        drive, rest = self.pub.as_posix().split(":", 1)
        self.assert_all(0, self.plain, [f'cd "/{drive.lower()}{rest}" && gh pr create'])

    @unittest.skipUnless(os.name == "nt", "backslash paths exist on Windows only")
    def test_unquoted_backslash_path_depends_on_the_shell(self):
        command = f"cd {self.pub}; gh pr create"
        self.assertEqual(self.claude(command, self.plain, tool="PowerShell")[0], 0)
        self.assertEqual(self.claude(command, self.pub, tool="Bash")[0], 2)

    def test_antigravity_command_directory_beats_the_workspace(self):
        self.assertEqual(self.antigravity("gh pr create", self.pub, cwd=self.priv)["decision"], "deny")
        self.assertEqual(self.antigravity("gh pr create", self.priv, cwd=self.pub)["decision"], "allow")

    def test_antigravity_command_names_the_target(self):
        self.assertEqual(self.antigravity(f'cd "{self.priv}"; gh pr create', self.pub)["decision"], "deny")
        self.assertEqual(self.antigravity("gh pr create -R o/pub", self.priv)["decision"], "allow")

    def test_antigravity_workspace_path_is_the_fallback_directory(self):
        self.assertEqual(self.antigravity("gh pr create", self.pub)["decision"], "allow")
        self.assertEqual(self.antigravity("gh pr create", self.priv)["decision"], "deny")


if __name__ == "__main__":
    unittest.main()
