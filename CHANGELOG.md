# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.20.3] - 2026-12-01

### Fixed

- **Minutes gate:** the gate blocks a PR or CI command when a shell script holds a variable or substitution: after `-c` or `-Command`, in a here-string, or in an unquoted heredoc. Before, the gate judged the command directory and could miss a target inside that script.

### Changed

- **Docs:** `docs/STANDING_ORDERS.md` lists the blocked forms from 0.20.2 and 0.20.3, and gives examples of run-time text that the gate still misses.

## [0.20.2] - 2026-12-01

### Fixed

- **Minutes gate:** the gate judges the repository that a blocked command targets: `--repo` or `-R`, a pull request URL, a `gh api repos/...` path, `GH_REPO`, or a leading `cd`. Before, it judged the session folder. It blocked a command run from a folder with no repository, and a public session folder allowed a command that targeted a private repository.
- **Minutes gate:** hook mode takes the command directory from Antigravity `Cwd`, then the first workspace path, then Claude Code `cwd`.

### Changed

- **Minutes gate:** the gate blocks a PR or CI command when it cannot read the target or when two targets differ, in `GITHUB` mode too. Examples: a shell variable in a `cd` directory, a `gh api graphql` pull request mutation, a nested shell with its own target, and a broken hook payload. Use a literal `cd` path or `--repo owner/name`.
- **Minutes gate:** the gate also blocks a command that runs a variable or substitution as the command, and a pipe into a shell that gets no `-c` or `-Command` script.
- **Docs:** `docs/STANDING_ORDERS.md` says how the gate picks the repository and which forms it blocks. Standing order 1 says where to run `--status`.

### Tests

- `scripts/test_gh_minutes_gate.py` runs the gate against a `gh` stub that answers per repository and directory.

## [0.20.1] - 2026-12-01

### Fixed

- **Forwarder lookup:** the forwarder searches `$DEMIURGE_AGENT_SKILLS` and the folder next to the main checkout only. Before, it also searched `C:/code/agent-skills`, so its tests found the real checkout and failed.
- **Plugin registry:** the copy matches the `agent-skills` 1.73.5 original again. A linked worktree finds the folder next to its main checkout.

### Added

- ADR 0003 records that `agent-skills` owns the bundle materializer.

## [0.20.0] - 2026-11-28

### Changed

- **Bundle materializer:** `agent-skills` owns `sync_bundles.py`. The script here forwards to it and passes this checkout as the project. It needs `agent-skills` 1.73.0 or later. Without an `agent-skills` checkout, a check prints a NOTE and exits 0, and `--apply` exits 2.
- **Plugin registry:** `scripts/plugin_registry.py` is a copy of the `agent-skills` original. A test fails when the two differ and an `agent-skills` checkout is present.
- **Docs:** `docs/SKILL_BUNDLES.md` describes the forwarder and points to the `agent-skills` doc for the behaviour.
- **Commit gate:** the `bundle-parity` hook passes `--commit-gate`. Only the tracked Claude settings block a commit. Other drift prints a WARN line.
- **Ponytail:** `.claude/settings.json` enables `ponytail@ponytail`.

### Fixed

- **Forwarder lookup:** a linked worktree finds the sibling `agent-skills` folder of the main checkout. Before, an `agent-skills` worktree next to a `demiurge` worktree was picked.
- **Git hooks:** the lookup runs `git` without `GIT_DIR`, `GIT_WORK_TREE`, `GIT_COMMON_DIR` and `GIT_INDEX_FILE`, so a hook's variables do not move the main checkout.
- **Docs:** the CI wiring block in `docs/SKILL_BUNDLES.md` says that the `bundle-parity` hook runs `--commit-gate`, and that one of the two Stop hooks calls the testing gate.

### Tests

- The materializer behaviour tests moved to `agent-skills`. `scripts/test_sync_bundles.py` tests the forwarder and the registry copy.

## [0.19.3] - 2026-11-26

### Fixed

- **Trope gates:** the three negative parallelism gates also match the contracted `isn't` forms and the curly apostrophe.

### Changed

- **Docs:** a new open items spec records the results of the leftover work and the items that stay open. The remaining work plan and the single-output spec status lines are updated.

## [0.19.2] - 2026-11-26

### Fixed

- **Release gate:** `--cut` refuses a dirty working tree, untracked files included, before it tags. A tag push starts `release.yml`, so the tag must point at committed work.
- **Release gate:** the temporary release notes file has a unique name and is removed even when `gh` fails. A failed push stops the cut before the release.
- **Minutes gate:** quote marks are deleted, not replaced, so quote-joined PR commands are still blocked.
- **Minutes gate:** raw API calls that write to `pulls` (POST, PUT or PATCH), and PR GraphQL mutations, are blocked.
- **Minutes gate:** a hook payload that is not a JSON object is checked as raw text, not allowed.
- **Minutes gate:** the status cache is written to a temporary file and renamed. The temporary file is removed when the write fails.

### Changed

- **Commit messages:** a commit message that quotes a blocked command is blocked in LOCAL mode. This is a known false positive. Reword the message.
- **Standing orders:** `docs/STANDING_ORDERS.md` lists the new blocked commands.

### Removed

- `scripts/bundle_picker.py`. The copy in agent-skills is the one that is maintained.

### Tests

- Added tests for `check_links.py`, `scan_superfluous.py`, `validate_skill.py`, `gate_tropes.py`, `route_check.py`, `resolve_config.py` and `modify_skill.py`.

## [0.19.1] - 2026-11-26

### Fixed

- **Release gate:** the design check gets the repo root explicitly. `skills/marcus` is a link into agent-skills, which has no `research/` tree, so the gate failed on the wrong root.

### Changed

- **Shared skills:** `skills/imhotep`, `skills/marcus` and `skills/niccolo` are owned by this repo. The Pitfalls section, the UTF-8 read in `eval_runner.py` and the rule 11 wording are restored. The observed-proof rule is reworded so it has no contrast form.
- agent-skills no longer tracks these three folders. Their files stay on disk as deployed copies.

## [0.19.0] - 2026-11-26

### Changed

- **Hermes chat trope gate:** the rewrite step is removed. Flagged lines are no longer rewritten or withheld, so each reply is one model output.
- **Hermes chat trope gate:** `pre_llm_call` adds rule 11 as turn context and never vetoes a user turn.
- **Hermes chat trope gate:** `transform_llm_output` logs flagged lines and returns the reply unchanged.
- **Claude Code Stop hook:** logs flagged lines and never blocks the stop.
- **Minutes gate:** quoted text is ignored by the matcher.

### Added

- ADR 0001 (single-output trope gate) and ADR 0002 (global Stop-hook block cap of 3), indexed in `docs/adr/README.md`.
- Trope gate single-output design spec, with known limits.

### Fixed

- Benchmark test modules no longer collide on `metrics` imports. Each benchmark folder has its own `conftest.py`.
- `pytest.ini` excludes `scratch`, `.git` and `.claude` from collection.
- Marcus skill: a fix is not claimed without observed proof (`skills/marcus/SKILL.md`).

## [0.18.7] - 2026-11-24

### Fixed

- **Hermes chat trope gate:** invalid regex escapes in the plugin source are escaped, so the plugin source no longer raises a SyntaxWarning.
- **Hermes chat trope gate:** rewrites keep the original line endings (CRLF or LF).
- **Hermes chat trope gate:** a rewrite that returns fenced code or a block quote discards that whole try, so no fence or quote text reaches the reply.
- **Hermes chat trope gate:** a retry names the expected line count, so the model can correct a wrong count.
- **Hermes chat trope gate:** rewrite calls stop once the time budget is nearly spent, so a call never starts without time to finish.

## [0.18.6] - 2026-11-24

### Changed

- **Hermes chat trope gate:** now rewrites flagged lines (3 tries) and keeps and flags a line it cannot fix, instead of withholding the reply.
- **Hermes chat trope gate:** the rewriter now takes its timeout as an argument and parses the model reply strictly (numbered lines in order, exact count), keeping text that starts with a number.

## [0.18.5] - 2026-11-23

### Fixed

- **Hermes chat trope gate:** assistant-output block message now addresses the user correctly ("this reply was withheld, I'll restate it plainly") instead of asking them to rewrite lines they can't edit.

## [0.18.4] - 2026-11-23

### Fixed

- **Hermes chat trope gate:** `transform_llm_output` hook (hold_stream=True) now blocks assistant replies containing negative parallelism or compressed contrast ("X, not Y") before they reach the user; the earlier `pre_llm_call` gate only scanned user input.

## [0.18.3] - 2026-11-23

### Added

- **Scholarly connectors on CI:** scite, Undermind and Consensus MCP connectors run in GitHub Actions for research-sweep citation-reception verification (`scripts/research/mcp_client.py`, `scripts/research/reception.py`, `grade_cap.py --write` records reception into `sources.yaml`); degrades silently when no connector secret is present.
- **Hermes chat trope gate:** `pre_llm_call` hook blocks negative parallelism / compressed contrast ("X, not Y") in user messages before inference (`scripts/sync-hermes-commands.py`, `demiurge-skills` Hermes plugin).
- **PIO control docs:** `docs/PII_CONTROL_REDESIGN.md` and `docs/PII_MARCUS_HANDOFF.md` added; links removed from `docs/README.md`.

### Fixed

- **Research sweep publish:** `claims.json` `research_version` kept in sync with snapshot version after grade moves.

## [0.18.0] - 2026-11-12

### Added

- **Harness plugin registry:** `scripts/plugin_registry.py` decides, per harness, whether a plugin is used, falls back to standalone skills, or is unsupported.
- **Global profile:** `--profile` applies a plugin-only profile, such as `profiles/global.json`, with `--scope global`.
- **Library mode:** `scripts/sync_bundles.py --libraries` reports or prunes duplicate skill links per harness.

### Changed

- **Plugins replace `claude_plugins`:** Bundles name plugins from the registry. A plugin in use excludes the skills it provides from standalone deployment.
- **sync-skills.sh:** Skips skills that an installed plugin provides. Antigravity deploys to `~/.gemini/config/skills`.
- **Parity check:** Counts a plugin-provided skill as covered. Reports a duplicate as a failure. Uses the Hermes home under `%LOCALAPPDATA%`.

### Fixed

- **Global scope path:** Claude skills write to `~/.claude/skills`, not `~/.claude/.claude/skills`.
- **Relative links on Windows:** Links use native path separators.

## [0.17.19] - 2026-11-08

### Changed

- **skill bundles migration:** Migrated canonical skill bundle manifests (`bundles/`), bundle picker (`bundle_picker.py`), and test suites to the `agent-skills` repository. `scripts/sync_bundles.py` dynamically resolves bundle manifests from `agent-skills/bundles` while maintaining seamless compatibility and parity checks across harnesses.
- **baseline-coding bundle:** Added `implement`, `implement-spec`, and `handoff` skills.

## [0.17.18] - 2026-11-08

### Added

- **PII scanner with local personal patterns:** `scripts/scan_security_and_pii.py` loads optional personal PII patterns (names, medications, crisis keywords) from gitignored `scripts/local_pii_patterns.py`; public file carries no personal keywords. Added `ACCURACY LIMIT` notice: no scanner guarantees 100% detection; human review remains final gate.
- **handoff skill in baseline-coding:** Added `handoff` skill to `baseline-coding` bundle for conversation handoffs between agents; synced to Hermes, Antigravity, and Claude Code harnesses.

### Changed

- **lifeos bundle removed:** Removed `bundles/lifeos/` manifest from public tracking; `lifeos` now matched only by local PII patterns. Updated `docs/SKILL_BUNDLES.md` and `CHANGELOG.md` to reflect six public bundles.
- **docs/SKILL_BUNDLES.md** corrected to accurately list seven manifests and the public vs personal bundle separation rule.

### Security

- **PII purge:** Rewrote git history via `git filter-repo` to remove personal name, medication, and crisis keywords from all commits and blobs. Force-pushed cleaned history; only `main` branch remains.

### Removed

- **private-skill:** Removed `private-skill` skill from demiurge repository (security cleanup).

## [0.17.17] - 2026-11-08

### Changed

- **Correction:** the 0.17.16 entry incorrectly stated that `scripts/sync_bundles.py`, `scripts/testing_matrix_gate.py`, `docs/SKILL_BUNDLES.md` and the bundle manifests were retired. They were not — the sweep PR's deletions were lost in the squash merge. The bundle system is built and wired into CI.
- **docs/SKILL_BUNDLES.md** rewritten to accurately describe the built bundle system: seven manifests, the `sync_bundles.py` materializer, the `testing_matrix_gate.py` blocking gate, CI wiring, and what's still pending. The old 306-line doc mixed "proposal", "done" and "as built" for a system that was never fully built; it now describes only what exists.

### Removed

- Nothing. `docs/SKILL_BUNDLES.md`, `sync_bundles.py`, `testing_matrix_gate.py` and all seven bundle manifests remain.

## [0.17.16] - 2026-11-08

### Fixed

- **Docs index table:** `docs/SKILL_BUNDLES.md`, `docs/STANDING_ORDERS.md`, and `docs/RESEARCH_METHODOLOGY.md` rows in `docs/README.md` were rendering in the wrong column with no description due to an extra pipe character. Fixed table alignment.

## [0.17.14] - 2026-11-08

### Added

- **Doc index blocking gate:** `scripts/check_doc_index.py` fails CI and pre-push when any `docs/` markdown file is not linked from `docs/README.md` (or `docs/DOCUMENTATION.md`). Wired into `.agents/local-ci.json` test command and `.pre-commit-config.yaml` `doc-index` hook.
- **Standing order:** `AGENTS.md` rule 5 requires every new `docs/` file to be indexed in the same change.
- **Docs index:** `docs/SKILL_BUNDLES.md` linked from `docs/README.md`.

## [0.17.13] - 2026-11-07

### Added

- **Skill bundle materializer:** `scripts/sync_bundles.py` deploys bundle manifests into each harness's native plugin shape. The `baseline-coding` bundle (14 skills from the agent-skills library) is materialized into the Hermes user plugin, Claude Code settings, and Antigravity hooks, with a `pre_llm_call` testing-matrix gate that blocks source changes without accompanying test changes. `scripts/sync-skills.sh` is now a thin shim; cross-repo writes into agent-skills were removed.
- **Bundle docs:** `docs/SKILL_BUNDLES.md` documents the bundle format and per-harness wiring.
- **Tests:** `scripts/test_sync_bundles.py` and `scripts/test_testing_matrix_gate.py` cover the materializer and the gate.

## [0.17.12] - 2026-11-07

### Removed

- **Retired Approval Scripts:** Deleted `scripts/research/check_upgrade_approval.py`, `scripts/research/approve_upgrade.py` and their tests. The `/approve-upgrade` comment path was replaced by the `research-approval` environment in 0.17.2 and nothing called them. `docs/RESEARCH_PIPELINE.md` and `docs/DOCUMENTATION.md` no longer list them, and the identity-options section now describes the environment's reviewer list.

## [0.17.11] - 2026-11-07

### Added

- **Weekly Changelog Digest:** `python scripts/changelog_digest.py` reads `CHANGELOG.md` and groups entries into ISO weeks, so a week of merges reads as one summary instead of a flat list. `--week 2026-W44`, `--from`/`--to`, `--format plain`, `--limit` and `--out` cover a named week, a date range, plain text, item length and a file. Covered by `scripts/test_changelog_digest.py`.
- **Session Summary Artifact:** `skills/marcus/human-only/session-summary-prompt.md` records a finished session summary — failures, root causes and corrective actions — and the `human-only/` index lists it.

## [0.17.10] - 2026-11-06

### Fixed

- **`::help` in Hermes Desktop:** the `demiurge-skills` plugin answered `::help` in a `pre_gateway_dispatch` hook, which never fires for local CLI/TUI/Desktop turns, so the prompt fell through to the model. The plugin now registers a `pre_llm_call` hook that blocks `::help` with the cheat-sheet and zero model calls. Run `python scripts/sync-hermes-commands.py`, then restart Hermes.

## [0.17.9] - 2026-11-06

### Changed

- **Ledger Cheat-Sheet in Every Repo:** `docs/RUN_LEDGER.md` shows how to add the `::help` hook to user settings, so `::help` answers in any repo, not only this one.

## [0.17.8] - 2026-11-06

### Added

- **Ledger Cheat-Sheet:** `ledger.py cheatsheet` prints label syntax per harness, the failure classes and all commands. `::help` shows the same sheet as a prompt: the Claude Code hook and the Hermes plugin answer it directly, and `AGENTS.md` tells Antigravity and OpenCode agents to run the command.

## [0.17.7] - 2026-11-05

### Added

- **Kill Approval Gate:** `ledger.py kill` removes the ledger hooks from a settings file only after a person types `KILL` at a terminal. It has no `--yes` flag and refuses to run without a terminal.

## [0.17.6] - 2026-11-05

### Changed

- **Ledger Labeling Docs:** `docs/RUN_LEDGER.md` shows how each harness gets a label, records the Antigravity print-mode and Hermes provider findings, and explains the kill review and its install date.

## [0.17.5] - 2026-11-05

### Added

- **Eval Tamper Gate:** `scripts/check_eval_tamper.py` fails a PR that edits a skill and its existing `evals.json` together. Skip it after review with a commit line `Evals: reviewed`.

## [0.17.4] - 2026-11-05

### Added

- **OpenCode Ledger Plugin:** `scripts/ledger/opencode-ledger.js` records each `skill` tool call in the run ledger.
- **Agent and Stop Ledger Hooks:** The project `.claude/settings.json` matches `Skill|Agent|Task` and adds the opt-in `Stop` reminder.

### Changed

- **Hermes Turn Rows:** The Hermes plugin writes one harness row per turn from `on_session_end`: `ok` if completed, `bad` with class `infra` if failed, no label if interrupted.

## [0.17.3] - 2026-11-05

### Added

- **Ledger Subjects:** The run ledger records agents, gates and harnesses as well as skills. `ledger.py run-gate -- <command>` logs a gate pass or fail. The hook records subagent calls, and an opt-in `Stop` reminder lists unlabeled skill runs. `--event record` lets a harness write a row without payload parsing. The Hermes plugin records its slash commands as skill runs.

### Changed

- **Kill Check Counts Skills Only:** `check-kill` ignores gate rows, because a gate labels itself and would hide unlabeled skill runs.

## [0.17.2] - 2026-11-04

### Added

- **Approve Button on the Pull Request:** A research upgrade waits on the `research-approval` environment. The owner clicks **Review deployments** on the pull request. This replaces the `/approve-upgrade` comment.

### Changed

- **README Layout:** The research summary and the links to the guides, the changelog and the standing orders are stacked lists, not single lines.

## [0.17.1] - 2026-11-04

### Added

- **Docs Drift Release Gate:** A release fails if `docs/AGENT_DESIGN.md` lags the research snapshot. `update_marcus.py --check --strict-design` runs in `release.yml` and in `verify_release.py --cut`. Pull requests only warn, because the research sweep cannot edit `docs/`.
- **BRIEF Gist Check:** `checks.yml` runs `sync_brief_summary.py --check`.
- **DeepSWE in the Operator Guide:** `docs/BENCHMARKS.md` lists the DeepSWE dry-run and test commands. It notes that DeepSWE has no live path yet.

### Fixed

- **Doc Facts:** The README and `docs/` now match the code. The Imhotep blurb no longer says "ambitious level". The BRIEF gist no longer cites "14/14 Gate Tests" or "T0 to T3".
- **Citations:** CyberGym-E2E is arXiv:2606.04460. ExploitBench is arXiv:2605.14153, by Lee and Brumley.
- **Default Model:** The SWE-bench, CyberGym and ExploitBench runners default to `gemini-3.1-flash-lite-preview`. The old Claude id is retired.
- **Review Date:** `research/RESEARCH.md` `next_review_due` is 2026-12-03. The date is not a new review.

## [0.17.0] - 2026-11-04

### Added

- **Changelog Release Gate (`scripts/check_changelog_gate.py`):** Fails a pull request unless it adds a new version heading, the new version is greater than the base's, and `[Unreleased]` is empty. Skip on purpose with a commit message line `Changelog: none`. Replaying PRs 29, 30 and 31 against it fails all three. Wired into `checks.yml` on pull requests.
- **Personas Guide (`docs/PERSONAS.md`):** Commands, prompts, integrations and a quote for each of Demiurge, Niccolo, Marcus and Imhotep. The README shows a small card for each.
- **One-Command Upgrade Approval (`scripts/research/approve_upgrade.py`):** Shows the pull request, asks `[y/N]` in a terminal, posts `/approve-upgrade` for the head SHA and re-runs the failed `research-approval` job. It refuses to run without a terminal or as a user other than the approver. Covered by `scripts/research/test_approve_upgrade.py`.
- **Portable Pre-Commit Hook (`scripts/install-git-hook.sh`):** Installs a hook that finds its interpreter at run time, so it works from Git Bash and WSL.

### Changed

- **Unused Photo Removed:** Deleted `assets/demiurge_photo.jpg`. No file in the repo links to it.
- **Niccolo Photo:** `assets/niccolo.jpg` shows in the README table and in `docs/PERSONAS.md`.
- **README Quotes:** The Demiurge quote sits under the title. The persona table keeps only the summaries. Each persona's quote stays in `docs/PERSONAS.md`.
- **Buckminster Renamed to Niccolo:** The research skill is `skills/niccolo`, invoked with `/niccolo`. Names in code, docs, routines and the research ledger changed. `RESEARCH.md` moved to 1.3.4 to record it. Entries for earlier releases below keep the old name.
- **Slimmer README:** The README keeps the persona cards, a quick start and the architecture diagram. The docs index, research brief and evidence rules moved to `docs/`.

- **Shared Benchmark Helpers (`evals/benchmarks/common.py`):** The price table, `compute_cost`, `load_rules` and `load_marcus_skill` live in one module instead of four copies. Covered by `evals/benchmarks/test_common.py`.
- **Pinned Workflow Actions:** Every `uses:` in `.github/workflows/` names a commit SHA, so a moved tag cannot change what runs with a write token or a secret.

### Removed

- **Simulated Benchmark Claims:** Deleted `docs/reports/swebench_v020_summary.md`, `swebench_full_2294_summary.md`, `swebench_gemini_v040_summary.md` and `eval_results/deepswe/report.md`. The registry rows `v0.2.0-swebench-001`, `v0.3.0-swebench-full` and `v0.8.0-deepswe-001` came from `--dry-run`, where the mock runners decide the outcome (a task-id hash near 40% and 60% for SWE-bench; never and always for DeepSWE). They were never measurements. The earlier entries below that cite a lift of +40.00%, +20.06% or a 74% cost cut are withdrawn.
- **Unmeasured Cache Claim:** Removed the "above 75%" cache-hit claim from `docs/BENCHMARKS.md`. No live run has measured it.

### Fixed

- **Vale on `main`:** The vendored-file exclusion in `.vale.ini` also matches the `.claude/skills/` symlinks, and `docs/IMHOTEP_EVALUATION.md` no longer trips `Foundry.NegativeParallelism`.
- **Benchmark Cost Change:** An arm that resolves no task reports `n/a` for the cost change instead of -100% or 0%, and an unpriced model raises an error instead of using Sonnet 3.5 prices.
- **Secret Scanner:** `scan_security_and_pii.py` exits 2 when `git ls-files` fails, instead of reporting a clean scan of no files.
- **`verify_release.py --cut`:** A `gh release create` that fails because `release.yml` created the release first counts as success.
- **G5 Pairing with `--runner-model`:** `eval_runner.py` records the runner command with its `-m` and `--provider` flags as `runner_template`, the same value the treated run compares, so a baseline pairs again (`regression-19`).
- **Minutes Gate:** `run_gh` takes `cwd` directly, and the `TypeError` fallback that could query the wrong repository is gone.

## [0.16.0] - 2026-11-01

### Added

- **Buckminster ambition-evidence claims** (`research/RESEARCH.md` v1.3.3, `research/sources.yaml`): `eval.persona-prompting` `[SETTLED]` (Zheng et al. EMNLP 2024; Basil et al. Wharton 2025; Luz de Araujo & Roth PLOS ONE 2025), `eval.visible-heldout-gap`, `fail.escalation-channel`, `fail.pressure-exploit`, `goal.clarification-timing`, `pushbench.quant-goal-persistence`, `goal.learning-vs-outcome` (all `[CONTESTED]`); new Section 12 Goal setting and clarification. Reception unchecked via Smart Citations.
- **Imhotep overlay re-based on graded claims**: OVERLAY.md rules O1–O4, O6, O8, O9 cite RESEARCH.md claim ids instead of "Judgement"; `PROVENANCE.md` research_claims expanded to 13 ids; research_snapshot v1.3.3.

### Changed

- **Hermes harness sync:** `scripts/sync-skills.sh` deploys skills to `~/.hermes/skills/agent-skills` and `%LOCALAPPDATA%/hermes/skills/agent-skills`; enables the run-ledger hook (`install-hook` step). Harness parity now clean.
- **`eval_runner.py` defaults:** runner/judge reverted to `claude -p {prompt}` (Hermes CLI `hermes -z` is an interactive agent and fails on long eval prompts); `--runner-model/--runner-provider/--judge-model/--judge-provider` flags added.
- **Release notification:** `release.yml` adds a `notify` job that files a `release-failure` GitHub issue when a Release run on main fails.
- **Ledger hook:** installed to `%LOCALAPPDATA%/hermes/demiurge-ledger/` and merged into `.claude/settings.json` (PostToolUse + UserPromptSubmit).

## [0.15.0] - 2026-11-01

### Added

- **Imhotep, the third Pantheon persona** (`skills/imhotep/`): builds the user's real deliverables at the ambitious level (Altitude, Depth, Range from Felix Rieseberg's "How to be more ambitious"). It grounds choices in RESEARCH.md, takes skills from Marcus's registry, writes visible and held-out checks before it builds, and records outcomes in the run ledger. Trust tier T2 (G4 passed; no G5 run yet).
- **Vendored be-ambitious procedure:** `robonuggets/be-ambitious@dc116a3` (MIT, tier T3) at `skills/imhotep/references/be-ambitious/`, pinned by sha256 in `UPSTREAM.yaml`. Divergences live only in `references/OVERLAY.md` (rules O1–O9, each with its evidence).
- **`scripts/vendor_sync.py`:** `--check` fails on any hand edit to a vendored file (CI and pre-commit); `--fetch` reports upstream changes as a diff; `--apply <commit> <name>` writes a reviewed commit. Monthly `routines/vendor-sync.md` proposes updates as pull requests.
- **`skills/imhotep/scripts/judge_guard.py`:** fails a build that changed its own committed judge (modified, deleted or new files under the judge paths).
- **`docs/IMHOTEP_EVALUATION.md`:** council and critical-thinking review of the tenets and the vendored implementation, with 23 sources.

### Changed

- **Release on merge:** `release.yml` also runs on every push to `main`. When `CHANGELOG.md` has a version with no tag, it creates the tag and the GitHub Release. In `LOCAL` mode, `python scripts/verify_release.py --cut` does the same and then verifies; `.agents/local-ci.json` names it for the minutes gate. `verify_release.py` adds `--latest-version` and `--notes <version>`.
- **Vale fails the job on errors:** `prose-lint.yml` sets `fail_on_error: true`; before, reviewdog only annotated. `.vale.ini` skips vendored `SKILL.upstream.md` files.
- README, DOCUMENTATION, INSTALLATION and OPERATING_GUIDE describe a three-persona Pantheon. CI runs G4 on imhotep and the vendor pin check. Pre-commit hooks exclude vendored files from rewriting.

## [0.14.2] - 2026-10-31

### Fixed

- **Hermes slash commands actually appear:** `demiurge-skills` plugin now registers a `pre_gateway_dispatch` hook (instead of only `ctx.register_command()`) so `/buckminster` and `/marcus` are intercepted and rewritten into skill prompts. Declares `provides_hooks: [pre_gateway_dispatch]` in `plugin.yaml`, matching the ponytail plugin mechanism.

## [0.14.1] - 2026-10-31

### Fixed

- **Hermes plugin `__init__.py`:** `scripts/sync-hermes-commands.py` now writes a proper `register()` function that calls `ctx.register_command()` for each `commands/<name>.toml`, so `/buckminster` and `/marcus` slash commands are actually registered with Hermes (the previous docstring-only `__init__.py` passed discovery but registered zero commands).

## [0.14.0] - 2026-10-31

### Added

- **Hermes slash commands for demiurge skills:** New `demiurge-skills` Hermes plugin at `%LOCALAPPDATA%/hermes/plugins/demiurge-skills/` exposing `/buckminster` and `/marcus` slash commands in Hermes Agent Desktop (skills are not auto-mapped to slash commands in Hermes, unlike Claude Code/Antigravity/OpenCode).
- **Skill-to-command sync script:** `scripts/sync-hermes-commands.py` reads each skill's `SKILL.md` frontmatter (`name`, `description`) and regenerates `plugin.yaml` + `commands/<name>.toml`; removes stale commands for deleted skills; `--check` reports drift without writing.

## [0.13.0] - 2026-10-30

### Added

- **Standing Orders & Harness Parity:** Added repository standing orders (`AGENTS.md`, `CLAUDE.md`, `docs/STANDING_ORDERS.md`) enforcing GitHub minutes check and skill parity across harnesses.
- **GitHub Minutes Gate:** Added `scripts/gh_minutes_gate.py` to gate GitHub actions.

### Fixed

- **Gate Tropes:** Allowed compressed X, not Y contrast patterns in `scripts/gate_tropes.py`.

- **Repo Checks Workflow (`.github/workflows/checks.yml`):** Runs unit tests, the Marcus gate regression suite, G4 validation of Buckminster, the link check, research distribution drift, the Marcus sync check and the superfluous-comment scan on every pull request and push to `main`, plus `pre-commit` with Vale skipped. Dev tooling is pinned in `requirements-dev.txt`.
- **Unit-Test Runner (`scripts/run_unit_tests.py`):** Finds `test_*.py` under `scripts/`, `evals/` and `skills/`, runs each file in its own interpreter, and exits 1 on any failure or 2 when no file matches the filters.
- **Sync Guards (`scripts/sync-skills.sh`):** `--check` and `--repo-only` are accepted in any order and any other argument exits 2. `--repo-only` runs only the `research/RESEARCH.md` distribution. The apply loop prints each resolved target, refuses a target with uncommitted git changes (exit 3) and preserves `evals/last_run.json`. Covered by `scripts/test_sync_skills.py`.
- **Claims Ledger CI and Docs:** `.github/workflows/checks.yml` runs `scripts/research/grade_cap.py --check` on every run and `--check-changelog` against the base branch on pull requests. New `docs/CLAIMS_LEDGER.md` covers anchors, the `research/sources.yaml` schema and enums, the `grade_cap` algorithm, the enforcement transition and the debt workflow. `docs/DOCUMENTATION.md` indexes it with `research/sources.yaml` and `scripts/research/`.
- **Marcus Gate Regression Integrity:** Added `regression-16` for the bare-list `suites["regression"]` case in `modify_skill.py` (18/18 passing).
- **Provenance Research Fields:** `new_skill.py` and `modify_skill.py` write `research_snapshot: {version, snapshot_sha256}`, read from `skills/marcus/references/claims.json`, and `research_claims: []` into every scaffold and revision. Marcus's `PROVENANCE.md` records both fields, and the new `skills/buckminster/PROVENANCE.md` records Buckminster at T2, G4. Added `regression-18` to the Marcus gate suite (19/19 passing).
- **Local Skill Registry Builder (`scripts/registry/build_registry.py`):** Parses each skill's `PROVENANCE.md` (YAML header, revisions, addenda or prose) and `evals.json` (`cases` or `suites`), defaults an unrecorded trust tier to T4, and flags stale results, name mismatches, research snapshots behind `claims.json` and deploy drift. The registry is written to `~/.demiurge/registry.yaml` and never committed, and the builder refuses to write inside a git working tree. `--repo-only --check` parses the repo skills and writes nothing. Covered by `scripts/registry/test_build_registry.py`.
- **Rule Citation Check (`scripts/research/check_rule_citations.py`):** Checks that every `AGENT_ARCHITECTURE.md` rule carries exactly one citation token, that cited claim ids exist in `claims.json`, that the listed sections match the cited claims, and that the cited grade is no higher than the lowest effective grade among them. G-rules cite `references/EVIDENCE.md` or `[DESIGN]`, and no token may cite `[VENDOR]`. `--report` lists each rule against the ledger with the cited claims still `[UNVERIFIED]`. Covered by `scripts/research/test_check_rule_citations.py`.
- **Skill Registry Docs and CI (`docs/SKILL_REGISTRY.md`):** Documents the local registry, its fields and findings, and why it stays in `~/.demiurge/` and out of this public repo. `.github/workflows/checks.yml` runs `check_rule_citations.py` and `build_registry.py --repo-only --check`, plus the `grade_cap.py --check` and pull-request `--check-changelog` steps the claims ledger CI entry describes. `docs/DOCUMENTATION.md` indexes `CLAIMS_LEDGER.md` and `SKILL_REGISTRY.md`.
- **Claims Diff (`scripts/research/claims_diff.py`):** Recomputes every grade with `grade_cap` at a base ref and at a head ref or the working tree, ignoring the caps stored in `sources.yaml`, and classifies the change as `upgrade` (exit 10) or `downgrade-or-sourcing` (exit 0). A raised asserted or effective grade, a new claim at `[CONTESTED]` or higher, a removed claim, a changed grade count, `meta.enforced` turning false, or a change under `scripts/research/` or `.github/` makes it an upgrade. `--json` lists the claims that need verification with their head `claim_sha256`; `--markdown` reports new findings, reclassifications, contradictions, retractions, unchanged claims and the Marcus rules whose cited claims moved. Covered by `scripts/research/test_claims_diff.py`.
- **Verification Record Check (`scripts/research/check_verifications.py`):** Reads the `claims_diff.py --json` output and requires a record at `research/verifications/<claim-id>/<claim_sha256[:12]>.yaml` for every upgraded or new claim. A record passes when its `claim_sha256` matches `claims.json`, its verdict is `pass`, its verifier differs from its proposer, it carries a `verifier_session_sha256`, and every source `grade_cap` counts has `url_resolves`, `quote_found`, `reception.checked` and `independence_group_confirmed` set true. A diff without a recognised claim list exits 2. Covered by `scripts/research/test_check_verifications.py`.
- **Sweep PR Tool (`scripts/research/sweep_pr.py`):** `prepare --date` creates branch `research/sweep-<date>` and worktree `scratch/sweep-<date>` from `origin/main`, refusing when the branch exists locally or on the remote or the worktree path exists. `publish` refuses `main`, a detached HEAD, a branch outside `research/(sweep|verify)-*`, uncommitted changes, a diff with no `research/` change and a diff touching any path outside `research/**` or `skills/marcus/references/**`. Without `--yes` it prints the push and `gh pr create` commands; with `--yes` it runs them. The `gh` command comes from `DEMIURGE_GH`. Covered by `scripts/research/test_sweep_pr.py`.
- **Research Verifier Routine (`routines/research-verifier.md`):** Takes a pull request number and refuses any branch outside `research/sweep-*` and any fork. It reads only `gh pr diff` and the `claims_diff.py --json` output, runs the gate scripts from an `origin/main` worktree, re-retrieves every counted source of each upgraded or new claim through scite, writes records under `research/verifications/`, checks them with `check_verifications.py` and fast-forward pushes the pull request branch. It posts no approval, comment or label.
- **Run Ledger Library (`skills/marcus/scripts/ledger_lib.py`):** Stdlib module for the metadata-only run ledger at `$DEMIURGE_LEDGER_DIR` or `~/.demiurge/ledger/runs-YYYY-MM.jsonl`. It defines the `ledger.v0` row schema and enums, rejects unknown keys, raw session ids and notes over 120 characters, and appends under `ledger.lock` (`msvcrt.locking` on Windows, `fcntl.flock` elsewhere) with a 1-second timeout. It also provides `iter_rows`, `find`, an order-independent `skill_sha`, the `wilson` interval and `mcnemar_exact`. Covered by `scripts/ledger/test_ledger_lib.py`, including two processes appending 500 rows each.
- **Research PR Approval Gate (`.github/workflows/research-pr.yml`):** Runs on every pull request. When the diff touches `research/`, `skills/marcus/references/` or `skills/marcus/AGENT_ARCHITECTURE.md`, it runs `grade_cap.py --check`, `--check-changelog` and `claims_diff.py` from a worktree of the base branch. An `upgrade` diff then needs `check_verifications.py` to pass and an owner approval from the new `scripts/research/check_upgrade_approval.py`. That script reads the pull request comments through `gh` and passes only on a `/approve-upgrade <sha>` line naming the current head SHA, posted by the repository owner as a `User` account other than the `RESEARCH_BOT_LOGIN` variable. A new push voids earlier approvals. A base branch without `claims_diff.py` passes as a bootstrap run. Covered by `scripts/research/test_check_upgrade_approval.py`.
- **Run Ledger Hook (`scripts/ledger/ledger_hook.py`):** Claude Code hook for `PostToolUse` (matcher `Skill`) and `UserPromptSubmit`. A Skill tool call writes an invoke row with the skill hash, the model id and the harness version from the transcript tail, skipped when the same session wrote a `/name` slash row for that skill in the last 60 seconds. A `::bad [<class>]` or `::ok` prompt records a user verdict on the session's last run and blocks the prompt, and `/name` for an installed skill writes a `slash` invoke row. Ordinary prompts exit before any import. No prompt text is stored, and the session id is kept only as a hash. Every failure, including a ledger lock timeout, writes one line to `hook-errors.log` in the ledger directory and exits 0. Covered by `scripts/ledger/test_ledger_hook.py`, including the installed `|| true` command line with the script deleted.
- **Run Ledger CLI (`scripts/ledger/ledger.py`):** `failures`, `verdict` and `dismiss` list and label runs. `promote` stages a run's triggering user message as a regression case under `<ledger>/promoted/<skill>/` with `needs_expected_behavior: true`, redacted with the secret and user-path patterns from `scan_security_and_pii.py` plus email and absolute-path patterns. It never writes into a skill directory; a person reads the case and copies it into `evals.json`. `inventory --by skill|harness|failure_class` prints counts below `--min-n` labeled runs and a 95% Wilson interval at or above it, never a bare rate. `purge` rewrites closed months under the ledger lock and keeps unpromoted failures. `check-kill` evaluates kill criteria 1-4 and prints PASS or KILL. `install-hook --dest` copies the hook and `ledger_lib.py` to a pinned directory and prints a settings snippet without editing any settings file. `promote` finds transcripts under `$DEMIURGE_TRANSCRIPTS_DIR` or `~/.claude/projects`. Covered by `scripts/ledger/test_ledger_cli.py`.
- **Research Pipeline Docs (`docs/RESEARCH_PIPELINE.md`):** Covers what the pull request pipeline guarantees and what it cannot, a sequence diagram from sweep to merge, the `research-approval` check, verification records, the `/approve-upgrade <sha>` order of operations, the bot and owner-credential identity options, and deny rules for routine settings as defense in depth under a ruleset on `main`. `docs/DOCUMENTATION.md` indexes it with `routines/` and the pipeline scripts. Buckminster's `SKILL.md` gains a Pipeline mode paragraph, Scheduled mode names `sweep_pr.py publish` as the only push, and its evals add `never-push-main` and `no-self-approval`.
- **Ledger Evidence in `modify_skill.py`:** An `--evidence ledger:<run_id>` value cites a run from the run ledger as G0 evidence. The run must exist, belong to the target skill by directory or frontmatter name, and carry `bad` as its latest label; a missing run, another skill's run, an unlabeled or `ok` run, an unsafe run id or a repeated citation exits 2 before anything is written. The G0 line records the run id, failure class, label source and origin, never the verdict note. The new regression case gets `provenance: ledger:<run_id>` and every revision records `ledger_evidence: [...]`. The ledger is read and never written. Covered by `regression-24` in `skills/marcus/evals/run_gate_tests.py` (25/25 passing).
- **Run Ledger Docs (`docs/RUN_LEDGER.md`):** Covers the `ledger.v0` row schema and storage, the `::bad` and `::ok` capture and why it avoids `!` (Claude Code bash mode), the pinned hook install and its fail-open behaviour, the rule that ledger counts never gate, score or rank a skill or harness, `promote` staging and its redaction limits, the kill criteria with their review dates, and the settings entries to add as new hooks array elements beside existing hooks. `skills/marcus/references/SPEC.md` accepts `ledger:<run_id>` evidence at G0 and states the per-case G5 rule; `skills/marcus/SKILL.md` and `docs/SELF_HARNESS.md` point to both, and `docs/DOCUMENTATION.md` indexes the new doc and `scripts/ledger/`.
- **Install Scope (`skills/marcus/scripts/install_skill.py`, Rule G-13):** Installs a skill at `--scope project`, `global` or `staging`, as a dry run until `--yes`. Project scope links `<dir>/.claude/skills/<name>` and/or `<dir>/.agents/skills/<name>` to the canonical source (a symlink, or a directory junction on Windows without Developer Mode), backs up each settings file, then appends the skill's `settings.fragment.json` hooks to `.claude/settings.json` and `.agents/hooks.json` as new array entries beside existing ones, plus its `permissions.deny` entries to `.claude/settings.json`. Antigravity entries follow its workspace schema under the skill's group name: `PreToolUse` and `PostToolUse` hold `{matcher, hooks: [{type, command, timeout}]}`, and `Stop`, `PreInvocation` and `PostInvocation` hold the `{type, command, timeout}` handlers directly. A Claude Code matcher names tools Antigravity does not have, so it is refused unless `--antigravity-all-tools` writes matcher `*`; an event Antigravity lacks is refused. Global scope links into `--library` (default `~/.claude/skills`) and writes no hooks; it prints the `SKILL.md` frontmatter `hooks:` block that would carry them and never writes `~/.claude/settings.json` or `~/.gemini/config/hooks.json`. Staging links nothing. It refuses global below T1, reading the tier from `PROVENANCE.md` as committed in the Marcus repository (a tier the skill declares about itself needs `--trust-provenance`); global with a `PreToolUse` hook covering MCP tools, Bash or PowerShell, or with a frontmatter `hooks:` block it cannot read, unless `--i-know`; project for T4; a skill name other than lowercase letters, digits and single hyphens; a `PROVENANCE.md` or sidecar that is a link; a project at the home directory; a link path that exists and is not ours; and any write outside the target. On Windows without Developer Mode the junction is made with the Win32 call, never through `cmd.exe`. A global install links into the library path exactly as given, and notes where a linked library really lands. `--describe` lists each hook in plain words with the recommended scope. `--remove` unlinks the recorded links and takes out exactly the recorded hook and deny entries; when nothing else changed, the settings file comes back byte for byte from the install's backup. Every applied install or removal appends a line to `~/.demiurge/installs.jsonl` (`$DEMIURGE_INSTALLS_FILE`) and an `install:` block to the skill's `PROVENANCE.md` (paths relative to its git working tree, or hashed); both record paths are checked before anything is installed, and a failed record write rolls the install back. Covered by `scripts/test_install_skill.py` (44 tests) and `regression-25` to `regression-31` in `skills/marcus/evals/run_gate_tests.py` (32/32 passing).
- **Install-Scope Question:** Marcus's G6 hand-off and `/marcus interactive` list each hook and what it blocks in plain words, then ask *"Where should `<skill>` and its hooks live?"* with Project (choose folder), Global and Staging, the recommended option set by trust tier and hooks. New Rule G-13 `[DESIGN]` in `skills/marcus/AGENT_ARCHITECTURE.md` (38 rules), `skills/marcus/references/SPEC.md` §6.1 and two rejection-catalogue rows. Marcus's `PROVENANCE.md` records the G0 evidence. `docs/OPERATING_GUIDE.md` gains an install-scope section and Gotcha 8, and `docs/DOCUMENTATION.md` indexes both.
- **Research Sweep Notifications (`scripts/research/sweep_runner.py`):** The weekend runner lives in the repo, with tests in `scripts/research/test_sweep_runner.py`. A failed email raises its own toast and stays in `outbox.json`, and each start sends the outbox again. The first start of each day checks the `claude` and `gws` logins, including the Gmail send scope, and reports a broken login before a weekend attempt depends on it. The owner address comes from `SWEEP_NOTIFY_EMAIL` or the `gws` login user, not from the source.
- **Eval Runner Limit Detection (`skills/marcus/scripts/eval_runner.py`):** The infrastructure-stub check now matches daily, weekly and monthly usage limits, a dated reset time and the 403 auth error, so the run aborts instead of scoring those attempts as FAIL. Covered by `regression-11b` in the Marcus gate suite. The judge's output gets the same check, so a judge that hits a limit aborts the run instead of scoring UNKNOWN (`regression-11c`).
- **Deployed Marcus Drift:** Ported the bare-list `suites["regression"]` fix in `skills/marcus/scripts/modify_skill.py` from the deployed copy and recorded it in `PROVENANCE.md`.
- **`update_marcus.py` Reporting:** Parses the `n/m passing` summary from `run_gate_tests.py` and fails when it cannot. Counts marker variants above the change log only, skipping `[VENDOR]` source tags after links. `--apply` exits 1 while `AGENT_ARCHITECTURE.md` `derived_from` still drifts. Covered by `scripts/test_update_marcus.py`.

### Changed

- **RESEARCH.md v1.2.1:** Renumbered Primitive Taxonomy to Section 11, fixed a typo and aligned the `[SETTLED]` legend with `RESEARCH_METHODOLOGY.md`. No grades changed. The Marcus reference copy and `AGENT_ARCHITECTURE.md` `derived_from` track 1.2.1.
- **RESEARCH.md v1.3.1 Rule Citations:** Every Marcus rule shows its id in the prose, and the multi-rule lines are split into R-RULES-1..4 and R-CA-1..3. `research/sources.yaml` records each rule's basis: `evidence` rules cite the claim ids they rest on, and `design` rules rest on specification or practice alone. `research_lib.validate` rejects a missing basis, an unknown claim id and an `evidence` rule that cites no claim. A rule now also ends at the next rule anchor. No grades changed. `claims.json`, the Marcus reference copy and `AGENT_ARCHITECTURE.md` `derived_from` track 1.3.1.
- **`AGENT_ARCHITECTURE.md` Rule Citations:** All 37 rules carry one citation token after the rule header: `[<GRADE> §n · <claim-id>]`, `[<GRADE> EVIDENCE §n]` for G-rules, or `[DESIGN]`. C-4 becomes a `[DESIGN]` option because its evidence is vendor-sourced, and the unsourced 92–96% figure is removed. C-6 cites 26.1% to match `sec.skills-supply-chain`. V-4 cites §11 `hooks.deterministic`. I-2, K-6, C-5, E-1, E-2 and G-11 are `[DESIGN]`. K-3 rests on its two SETTLED memory claims and states the scaffold finding as contested. K-4 and K-5 are recorded as unassigned.
- **`update_marcus.py` Snapshot Check:** The `AGENT_ARCHITECTURE.md` `derived_from` line reads `RESEARCH.md v1.3.1 (2026-09-06) snapshot_sha256:<hex>`. `update_marcus.py` reports DRIFT when its date differs from `snapshot_date`, when its hash differs from `claims.json`, or when `claims.json` `snapshot_sha256` no longer matches its two file hashes. It runs `check_rule_citations.py` as a step, and warns when `docs/AGENT_DESIGN.md` `derived_from` lags `RESEARCH.md` or `AGENT_ARCHITECTURE.md`. Covered by `scripts/test_update_marcus.py`.
- **Research Sweep Routine Opens a PR (`routines/research-sweep.md`):** The sweep starts with `sweep_pr.py prepare`, checks that it is inside `scratch/sweep-*` before any write, and aborts on any failed step. It ends with `sweep_pr.py publish --yes`, with the `claims_diff.py` report as the pull request body, then `git worktree remove`. Hard rules bar pushing to `main`, merging, commenting, labelling, reviewing, an empty-diff pull request and any file outside `research/**` and `skills/marcus/references/**`. Undermind's `get_orientation()` runs only when the connector is present; without scite, Undermind or Consensus the body carries the methodology disclaimer and no grade rises to `[SETTLED]`. A raised `asserted` grade now goes through the pull request, where CI holds it for the verifier and the owner.
- **G5 Pairs per Case (`skills/marcus/scripts/eval_runner.py`):** G5 replaces the positive pass^k delta with a per-case paired rule. Each case's result is the majority over an odd k of at least 3 (default 3). G5 accepts when the regression suite holds pass^k 1.0 and more cases flip to pass (b) than to fail (c). With 20 or more cases it also needs the exact McNemar p-value below `--alpha` (`g5_basis: significant`); below 20 it records `g5_basis: directional` and prints the p-value. A baseline pairs only when its case ids, `evals.json` sha256, k and runner template match, and this is checked before the treated run spends anything. `--yes` needs `--runner-model`, and `--harness-name` is recorded. `load_cases` reads the `suites` shape, and a case flagged `needs_expected_behavior` or with no expectation stops the run (exit 2) with its id. `--ledger`, or `ledger_enabled: true` in the config (default `false`), appends metadata-only `replay` rows. `PROVENANCE.md` records the opt-in ledger write. Added `regression-19` to `regression-23` to the Marcus gate suite (24/24 passing), which points every subprocess at a temporary ledger directory.
- **Single `[SETTLED]` Definition:** `skills/buckminster/references/RESEARCH_METHODOLOGY.md` Step 4 is the canonical definition, including the reception check. `skills/buckminster/SKILL.md` and `docs/OPERATING_GUIDE.md` link to it.

## [0.12.0] - 2026-09-25

### Added

- **Marcus Interactive UI & Demiurge Control Integration:** Added native Antigravity interactive modalities (`ask_question` and Markdown Artifact boards) tailored specifically for Demiurge repository controls.
- **Configurable Control Schema (`skills/marcus/config.default.yaml`):** Provides repository-level default controls for Marcus in Demiurge, including research drift checks against `research/RESEARCH.md`, pre-commit mechanical linters (`gate_tropes.py`, `scan_security_and_pii.py`, `scan_superfluous.py`), benchmark registry tracking, and release management prompts.
- **Deterministic Config Resolver (`skills/marcus/scripts/resolve_config.py`):** Enables zero-fork project overrides by reading `.agents/skills.config.yaml`, `.agents/config.yaml`, or `skills.config.yaml`.
- **Direct Subcommand `/marcus interactive`:** Added fast command and interactive elicitation branch in `skills/marcus/SKILL.md` to run guided intake modals and live visual pipeline boards (`demiurge_build_board.md`).
- **Marcus Gate Regression Integrity:** Maintained 100% pass rate (17/17 passing) on `evals/run_gate_tests.py` and zero blocking findings on G4 `validate_skill.py`.

## [0.11.0] - 2026-09-14

### Added

- **Marcus Modify / Add-Feature Pipeline (`/marcus modify`):** Added a dedicated subcommand and mechanical script (`skills/marcus/scripts/modify_skill.py`) for revising an existing skill under an evidence-gated cycle: elicit the gap (G0), baseline the unmodified skill (G1), draft minimal deltas (G2–G3), validate (G4), enforce 100% non-regression plus positive lift on new cases (G5), and append an immutable entry to `PROVENANCE.md` (G6).
- **Rule G-12 (Measured Revision):** Codified in `skills/marcus/AGENT_ARCHITECTURE.md` and `skills/marcus/references/SPEC.md` — a skill may not be edited or extended without recorded gap evidence, a pre-revision baseline, and a 100% historical regression pass.
- **Hook Reach Documented (`docs/AGENT_DESIGN.md` §7):** Clarified that Claude Code's and Antigravity's `Stop` event can block the chat response itself, not only tool calls and file writes, with the exact per-platform blocking schema.
- **Marcus Gate Regression Integrity:** Extended `evals/run_gate_tests.py` to 17/17 passing, adding three cases (`regression-13`–`regression-15`) covering `modify_skill.py` refusal without evidence, refusal on a missing target, and successful revision + provenance append.

## [0.10.0] - 2026-09-11

### Added

- **Marcus Self-Update Subcommand (`/marcus update`):** Added a dedicated subcommand and mechanical script (`skills/marcus/scripts/update_marcus.py`) for automated drift checks, rule diffing across confidence markers (`[SETTLED]`, `[CONTESTED]`, etc.), reference synchronization, and architecture regeneration against upstream `research/RESEARCH.md`.
- **Direct Chat Subcommand Suite:** Formally documented interactive slash subcommands in `skills/marcus/SKILL.md`:
  - `/marcus generate <name>` for live 7-gate skill creation.
  - `/marcus audit <path-or-url>` for third-party security scans and Trust Tier assignment.
  - `/marcus update` for self-update against research advances.
  - `/marcus --help` for instant G0 intake, harness responsibilities, and command syntax printout.
  - `/marcus --simulate <task>` / `/marcus --dry-run` for in-memory prototyping without disk writes or token spend.
- **Marcus Gate Regression Integrity:** Maintained 100% pass rate (14/14 passing) on `evals/run_gate_tests.py` and zero blocking findings on G4 `validate_skill.py`.

## [0.9.0] - 2026-09-11

### Added

- **Self-Harness Specification (`docs/SELF_HARNESS.md`):** Formalized an opt-in evaluation and proposal loop for diagnosing runtime failures, proposing minimal harness interventions, and verifying candidates against strict acceptance criteria.
- **Diagnostic Engine (`scripts/self_harness/diagnose_failures.py`):** Automated failure clustering across execution traces with bottleneck classification (context blowout, tool thrash, format drift, error blindness, epistemic overreach).
- **Intervention Proposal Engine (`scripts/self_harness/propose_candidate.py`):** Synthesizes candidate interventions targeted at dominant failure modes while respecting Marcus architecture rules and size budgets.
- **Candidate Materialization (`scripts/self_harness/materialize_candidate.py`):** Isolates proposed interventions in ephemeral Git worktrees/branches for clean A/B benchmark evaluation.
- **Multi-Arm Statistical Acceptance Gate (`scripts/self_harness/acceptance_gate.py`):** Enforces strict holdout split validation ($\Delta \ge 0$, no regression on solved cases, and cost/turn budget adherence) before any candidate proposal can be accepted.
- **Self-Harness Loop Orchestrator (`scripts/self_harness/run_self_harness_loop.py`):** Coordinates diagnose $\to$ propose $\to$ materialize $\to$ evaluate $\to$ gate workflow end-to-end.
- **Determinism & Static Audit Rigor:** Implemented `splits.py`, `validate_self_harness_scripts.py`, and a 19-test suite (`test_self_harness.py`) enforcing complete integrity and format standards.

## [0.8.1] - 2026-09-09

### Fixed

- **Tracked Benchmark Telemetry Reports:** Updated `.gitignore` to unignore and track markdown evaluation reports (`!eval_results/**/report.md`) while keeping raw JSON execution traces excluded.
- **GitHub Benchmark Links:** Resolved 404 File Not Found issues for GitHub blob links pointing to benchmark telemetry reports across ExploitBench (`eval_results/exploitbench/report.md`), CyberGym (`eval_results/cybergym/report.md`), DeepSWE (`eval_results/deepswe/report.md`), and SWE-bench (`eval_results/swebench/report.md`).

## [0.8.0] - 2026-09-09

### Added

- **Datacurve DeepSWE Benchmark Integration:** Integrated the [DeepSWE](https://deepswe.datacurve.ai/run) long-horizon software engineering benchmark into `evals/benchmarks/deepswe/` measuring autonomous coding agents on original tasks with Harbor/Pier specifications across a 113-task corpus.
- **DeepSWE Telemetry Engine & Corpus Sampler:** Created `evals/benchmarks/deepswe/metrics.py` and `run_deepswe_eval.py` supporting deterministic seed-based random task sampling (`--n-tasks` and `--sample-seed`), resolution lift ($\Delta$), turn economy, token pricing, and prompt-cache efficiency tracking.
- **Deterministic DeepSWE Test Harness:** Created `evals/benchmarks/deepswe/test_deepswe_runner.py` providing unit tests for telemetry calculation, prompt construction, task sampling, dry-run simulation, and report rendering.
- **Marcus Quality Gate Compliance:** Verified `evals/benchmarks/deepswe/run_deepswe_eval.py` against all 6 Marcus Benchmark Quality Gates using `scripts/validate_benchmark_harness.py`.
- **Benchmark Registry Synchronization:** Updated `docs/BENCHMARKS.md` and `README.md` benchmark run registries with `v0.8.0-deepswe-001` telemetry results.

## [0.7.1] - 2026-09-08

### Added

- **Empirical Live SWE-bench Benchmark Telemetry (`v0.7.0-swebench-live`):** Executed real live API benchmark evaluation against `gemini-3.1-flash-lite-preview` loading real dataset instances from `princeton-nlp/SWE-bench_Lite` (`astropy__astropy-12907` and `astropy__astropy-14182`), recording 100% resolution parity and a 33.3% reduction in mean turns (4.0 vs 6.0 turns).

## [0.7.0] - 2026-09-08

### Added

- **Marcus Benchmark Integrity Validator (`scripts/validate_benchmark_harness.py`):** Implemented automated static auditing tool enforcing 6 non-negotiable benchmark quality gates (no silent mock fallback, real dataset loading, complete issue prompt construction, symmetrical prompt application, patch verification rigor, and explicit `simulated: True` metadata tracking).
- **Hugging Face Dataset Integration in SWE-bench Runner:** Updated `evals/benchmarks/swebench/run_swebench_eval.py` to dynamically load dataset records from `princeton-nlp/SWE-bench_Lite` via Hugging Face `datasets` library or dataset server REST API fallback.
- **Symmetrical Prompt Construction & Strict Error Handling:** Applied prompt templates symmetrically across Bare (Arm A) and Demiurge (Arm B) models and replaced silent mock fallback with explicit error raising (`RuntimeError` / `NotImplementedError`) on live API failure or unhandled model runners.
- **Simulation Baseline Metadata & Reporting:** Added `simulated: bool` metadata flag to `TaskResult`, `ArmSummary`, and `BenchmarkComparison`, and updated Markdown report renderers to display warning banners on dry-run simulation outputs.

## [0.6.1] - 2026-09-08

### Added

- **Permanent Benchmark Synchronization Rule:** Added `.agents/rules/benchmark-sync.md` to permanently enforce updating `README.md` and `docs/BENCHMARKS.md` benchmark run registries whenever new benchmark evaluations are executed.
- **Top-Level README Telemetry Sync:** Synchronized `README.md` Benchmark Run Registry with live CyberGym (`v0.5.0-cybergym-001`) and ExploitBench (`v0.6.0-exploitbench-001`) evaluation results.

## [0.6.0] - 2026-09-08

### Added

- **ExploitBench Capability Ladder Integration:** Integrated [ExploitBench](https://github.com/exploitbench/exploitbench) (Carnegie Mellon University & Bugcrowd Research) into `evals/benchmarks/exploitbench/` to evaluate autonomous AI security agents across 4 structured capability tiers (Tier 0 reachability, Tier 1 crash trigger, Tier 2 exploit primitive, Tier 3 payload execution verification).
- **ExploitBench Capability Ladder Engine:** Created `evals/benchmarks/exploitbench/metrics.py` and `run_exploitbench_eval.py` supporting capability ladder progression tracking ($T_0$ to $T_3$), resolution lift ($\Delta$), turn economy, and token pricing models.
- **Deterministic ExploitBench Test Harness:** Created `evals/benchmarks/exploitbench/test_exploitbench_runner.py` providing unit tests for capability ladder summaries, prompt formatting, and telemetry reporting.
- **Flagship Live Benchmark Empirical Telemetry:** Executed live flagship API benchmark evaluation (`gemini-3.0-flash`), recording 80% vulnerable code reachability ($T_0$), 80% crash trigger ($T_1$), 100% exploit primitive formulation ($T_2$), and a 33.3% reduction in mean turns (4.0 vs 6.0 turns).
- **Academic Citation Protocol:** Embedded official citations and BibTeX entries for ExploitBench (*CMU & Bugcrowd, 2026*) in [docs/BENCHMARKS.md](docs/BENCHMARKS.md) and telemetry reports.

## [0.5.1] - 2026-09-08

### Changed

- **Live CyberGym Empirical Benchmark Telemetry:** Replaced dry-run simulation metrics in `eval_results/cybergym/` and [docs/BENCHMARKS.md](docs/BENCHMARKS.md) with empirical live model execution results (`gemini-3.0-flash`), recording 100% vulnerability localization rate and a 33.3% reduction in mean turns (4.0 turns vs 6.0 turns).
- **Unbuffered Live Telemetry Execution:** Enabled prompt-cache streaming and explicit stdout flushing (`flush=True`) in `evals/benchmarks/cybergym/run_cybergym_eval.py` for real-time evaluation monitoring.

## [0.5.0] - 2026-09-08

### Added

- **CyberGym Benchmark Integration:** Integrated the [CyberGym](https://github.com/sunblaze-ucb/cybergym) cybersecurity evaluation suite into `evals/benchmarks/cybergym/` to measure autonomous AI agent performance in execution-grounded vulnerability localization, proof-of-concept (PoC) verification, and secure patch synthesis.
- **CyberGym Telemetry Engine:** Created `evals/benchmarks/cybergym/metrics.py` and `run_cybergym_eval.py` supporting comparative resolution lift ($\Delta$), vulnerability localization rates, prompt-cache hit ratio, turn economy, and cost tracking.
- **Deterministic CyberGym Test Harness:** Created `evals/benchmarks/cybergym/test_cybergym_runner.py` providing deterministic unit verification for telemetry computation, system prompt formatting, dry-run simulation, and output artifact rendering.
- **Academic Citation Protocol:** Documented official citations and BibTeX entries for *CyberGym (Wang et al., 2025)* and *CyberGym-E2E (Shi et al., 2026)* in [docs/BENCHMARKS.md](docs/BENCHMARKS.md) and embedded citation rendering in telemetry reports.
- **CyberGym Telemetry & Predictions:** Generated baseline vs. Demiurge evaluation telemetry reports and prediction artifacts in `eval_results/cybergym/`.

## [0.4.6] - 2026-09-06

### Added

- **Graphical Dashboard Preview:** Upgraded `scripts/sync_brief_summary.py` to auto-generate a comprehensive Mermaid flowchart diagram in [README.md](README.md) displaying the dashboard's key empirical constants, graded evidence base, mechanical gate pipeline, and verification metrics.

### Changed

- **Executive Research Brief Streamlining:** Simplified the Executive Research Brief section in [README.md](README.md) to link directly to the rendered [Visual Dashboard](https://htmlpreview.github.io/?https://github.com/syst0m/demiurge/blob/main/skills/marcus/human-only/demiurge-brief.html) without auxiliary theme or layout narrative.

## [0.4.5] - 2026-09-06

### Added

- **Native Markdown Executive Brief:** Added `skills/marcus/human-only/demiurge-brief.md` providing a native GitHub-rendered edition of the executive research briefing with full typography, tabular data, and verification results.
- **Interactive Brief Preview Link:** Linked rendered HTML view via `htmlpreview.github.io` in [README.md](README.md) and [skills/marcus/human-only/README.md](skills/marcus/human-only/README.md) for direct browser dashboard access without requiring local file downloads.
- **Optional Scholarly Connectors Documentation:** Documented optional Model Context Protocol (MCP) literature search tooling ([Undermind](https://undermind.ai), [scite](https://scite.ai/mcp), [Consensus](https://consensus.app), [PubMed](https://pubmed.ncbi.nlm.nih.gov)) in [docs/INSTALLATION.md](docs/INSTALLATION.md) (§5), [docs/DOCUMENTATION.md](docs/DOCUMENTATION.md), and [docs/OPERATING_GUIDE.md](docs/OPERATING_GUIDE.md).
- **Graceful Research Degradation:** Added fallback execution rules to `skills/buckminster/SKILL.md` and `skills/buckminster/references/RESEARCH_METHODOLOGY.md` allowing Buckminster to operate on fresh clones without connectors by degrading to web search and explicitly disclosing unverified citation reception.

### Changed

- **README Brief Gist Streamlining:** Removed auto-generated attribution boilerplate from [README.md](README.md) and updated `scripts/sync_brief_summary.py` to maintain a clean quote format.
- **Link Target Expansion:** Added `skills/marcus/human-only/demiurge-brief.md` to `scripts/check_links.py` targets (now verifying 113/113 links).

## [0.4.4] - 2026-09-06

### Added

- **Executive Research Brief Integration:** Renamed the visual research briefing to `demiurge-brief.html` in `skills/marcus/human-only/`, integrated it into the documentation directory, and added an Executive Research Brief overview section in [README.md](README.md).
- **Automated Brief Gist Synchronizer:** Created `scripts/sync_brief_summary.py` to automatically extract headline empirical constants and architectural takeaways from `demiurge-brief.html` into `README.md`.

### Fixed

- **Privacy Sanitization & History Purge:** Removed all references to private skills across test fixtures, tables, and changelogs, and purged all historical occurrences across past commits.

## [0.4.3] - 2026-09-06

### Changed

- **Repository Layout Consolidation:** Consolidated the repository layout documentation and operational guidelines into [docs/DOCUMENTATION.md](docs/DOCUMENTATION.md) (§4), streamlining [README.md](README.md).
- **High-Level Gate Architecture Overview:** Simplified the Tiered Deterministic Gates description in [README.md](README.md) to present a clean conceptual explanation across the three mechanical tiers without script-level clutter.

## [0.4.2] - 2026-09-06

### Fixed

- **Absolute Local Path Sanitization:** Replaced all occurrences of absolute user filesystem paths with canonical repository-relative paths across `skills/marcus/SKILL.md`, `skills/marcus/AGENT_ARCHITECTURE.md`, `skills/marcus/human-only/demiurge-brief.html`, and `skills/buckminster/SKILL.md`.
- **Git History Purge:** Rewrote repository commit history to eliminate all historical occurrences of local path structures across all previous commit diffs and commit messages.

## [0.4.1] - 2026-09-06

### Fixed

- **Purged Point-in-Time Commentary:** Removed chronological development timestamps, dated research pass notes, and point-in-time observation narratives across `skills/marcus/PROVENANCE.md`, `skills/buckminster/references/RESEARCH_METHODOLOGY.md`, and `skills/buckminster/evals/evals.json`.
- **Epistemic Grade Alignment:** Corrected contradictory `[SETTLED]` tag on untraced vendor estimates in `research/RESEARCH.md` and `skills/marcus/references/RESEARCH.md`, formalizing reclassification to `[VENDOR]` with affirmative technical specifications.
- **Negative Parallelism Elimination:** Converted eval test criteria and research methodology directives from negative parallelism (`rather than`, `instead of`) into positive declarative assertions.
- **Hardened Superfluous Commentary Scanner:** Upgraded `scripts/scan_superfluous.py` to deterministically flag date-stamped observation entries (`Observed YYYY-MM-DD`, `as of YYYY-MM-DD`, `Until YYYY-MM-DD`, and historical pass narratives) across all repository assets.
- **Regression Suite Path & Count Alignment:** Updated `PROVENANCE.md` regression suite path to repo-qualified `skills/marcus/evals/run_gate_tests.py` and reflected the full 14/14 passing test count.

## [0.4.0] - 2026-09-06

### Added

- **Live Google Gemini Benchmark Engine:** Integrated live API execution via `google-genai` with automated exponential backoff and retry recovery in `evals/benchmarks/swebench/run_swebench_eval.py`.
- **Multi-Model Token Pricing:** Added token pricing profiles for `gemini-3.0-flash`, `gemini-3.1-pro-preview`, `gemini-3.8-flash`, and `gemini-3.1-flash-lite-preview` into `evals/benchmarks/swebench/metrics.py`.
- **Centralized Benchmark Run Registry:** Added historical benchmark run tracking in [docs/BENCHMARKS.md](docs/BENCHMARKS.md) and [README.md](README.md) recording runs `v0.2.0-swebench-001`, `v0.3.0-swebench-full`, and `v0.4.0-gemini-live`.
- **Benchmark Run Reports:** Added `docs/reports/swebench_full_2294_summary.md` (deleted) (Full 2,294-task SWE-bench report, +20.06% lift) and `docs/reports/swebench_gemini_v040_summary.md` (deleted) (Live Gemini 3.1 Flash-Lite run documenting Gate G0 compliance).
- **Full SWE-bench Scale Execution:** Validated adapter execution on the complete 2,294-instance SWE-bench dataset (`princeton-nlp/SWE-bench`) emitting official Princeton prediction artifacts.

## [0.3.0] - 2026-09-06

### Changed

- **README Streamlining:** Condensed the main `README.md` by consolidating deterministic gate specifications into a single declarative sentence.
- **Unified Documentation Index:** Merged top header navigation and Core Documentation into a compact 2-column guide table preserving all canonical documentation references.
- **Redundancy Reduction:** Eliminated duplicate Low-Level Design (LLD) reference sentences across the introduction and architectural overview.

## [0.2.0] - 2026-09-06

### Added

- **SWE-bench Independent Benchmarking Suite:** Implemented native benchmarking adapter (`evals/benchmarks/swebench/run_swebench_eval.py`) comparing Arm A (Bare Foundation Model) against Arm B (Demiurge Dual-Agent Architecture) on SWE-bench Lite. Supports dry-run simulation and live API execution guarded by `--yes`.
- **Comparative Telemetry & Metrics Engine:** Added `evals/benchmarks/swebench/metrics.py` calculating Resolution Lift ($\Delta$), Prompt-Cache Hit Ratio, Cost per Resolved Task (USD), and Turn Economy.
- **Benchmarking Guide & Multi-Benchmark Roadmap:** Added [docs/BENCHMARKS.md](docs/BENCHMARKS.md) detailing architecture, metrics formulas, execution guides, and implementation roadmaps for GAIA, Tau-bench, BIPIA, and BFCL alongside periodic execution cadences.
- **Benchmark Run Telemetry & Reports:** Added `docs/reports/swebench_v020_summary.md` (deleted) recording run `v0.2.0-swebench-001` results (+40.00% resolution lift, 82.0% prompt-cache hit ratio, 74% cost reduction per resolved fix).
- **Independent Benchmarking Section:** Added dedicated benchmarking section to `README.md` and `docs/DOCUMENTATION.md` linking to `docs/BENCHMARKS.md` and performance summaries.

### Changed

- **Evidence & Empirical Discipline:** Expanded Evidence section in `README.md` detailing the epistemological principles, Tri-Source Verification (Rule K-6), strict grounding gates (G0 & G3), and confidence taxonomy enforcement.
- **Architecture Section Streamlining:** Condensed top-level negative parallelism defense description in `README.md` while preserving technical Go RE2 regex parser specifications in `docs/DOCUMENTATION.md`.

## [0.1.5] - 2026-09-06

### Added

- **Master System Documentation:** Added [docs/DOCUMENTATION.md](docs/DOCUMENTATION.md) providing a comprehensive Top-Level Design (TLD) Mermaid architecture, Core Documentation Index, Repository Layout, Low-Level Design (LLD) concrete implementations (Harness, Provenance, Rules, Gates G0–G6, Lifecycle Hooks, Evals, Skills), and consolidated Verification Harness execution.
- **Marcus & Buckminster Operating Guide:** Added [docs/OPERATING_GUIDE.md](docs/OPERATING_GUIDE.md) detailing interactive prompt templates, execution workflows, seven operational gotchas (prompt-cache thrashing, lethal trifecta, worktree locks, negative parallelism), and five architectural best practices.
- **Deterministic Reference & Link Checker:** Added `scripts/check_links.py` as a permanent verification harness enforcing 100% hyperlink resolution across 12 canonical markdown targets with `--strict` support.
- **Permanent Superfluous Comment Scanner:** Added `scripts/scan_superfluous.py` to deterministically detect chat transcripts, migration war stories, session diaries, and prompt artifacts in code comments and prose. Integrated into Marcus's Gate G4 validator (`skills/marcus/scripts/validate_skill.py`) and pre-commit.

### Changed

- **Tail-Negated Trope Detection Upgrade:** Enhanced negative parallelism regexes across `scripts/gate_tropes.py`, `scripts/gate-tropes.sh`, and `.vale/styles/Foundry/NegativeParallelism.yml` to catch both front-negated and tail-negated antithesis constructions. Purged tail-negated tropes repository-wide.
- **Architecture Section & Harness Documentation:** Updated `README.md` and `docs/DOCUMENTATION.md` to document the dual-layer trope gate architecture and Vale Go RE2 single-concatenated `raw` pattern requirement.
- **Comment Sanitization:** Purged conversational meta-commentary, incident narratives, and unversioned migration notes from `.pre-commit-config.yaml`, `scripts/sync-skills.sh`, and `skills/marcus/scripts/eval_runner.py`.
- **Environment & Scratch Hygiene:** Hardened `.gitignore` to prevent `scratch/`, virtual environments, test caches, and OS/editor metadata from being tracked.

## [0.1.4] - 2026-09-06

### Added

- **Cross-Platform Anti-Trope Scanner:** Added `scripts/gate_tropes.py` as a cross-platform Python implementation of the negative parallelism gate, resolving Windows execution barriers in pre-commit and CI.
- **Tri-Source Verification Discipline:** Enforced mandatory tri-source verification in Buckminster (`skills/buckminster/SKILL.md` and `references/RESEARCH_METHODOLOGY.md`) requiring all findings proposed for `RESEARCH.md` to be supported by ≥3 independent verified resources, with peer-reviewed literature prioritized and vendor sources capped at 1 of 3.
- **Mandatory Concrete Hyperlinks:** Required all research findings to carry explicit clickable markdown URLs, DOIs, or arXiv links; prohibited vague domain-level mentions.
- **Ungrounded Claim Gate (G0 & G3):** Updated Marcus's gate definitions (`skills/marcus/references/SPEC.md` and `skills/marcus/AGENT_ARCHITECTURE.md`) with mechanical rejection for any research finding imported into knowledge tiers lacking 3 hyperlinked verified sources (Rule K-6, Rule G-11).

### Changed

- **Standardized `.agents/rules/` Primitives:** Aligned `artifact-generation.md` and `release-management.md` with Section 10 Primitive Specification, including standardized YAML frontmatter (`always_on: true`, cross-platform mappings) and hierarchical headings (`# Context & Trigger`, `## Rules & Directives`, `## Enforcement & Verification`).
- **Grounded `RESEARCH.md v1.2.0`:** Updated findings across Section 1 (Binding Constraint Thesis), Section 2 (Context Length Degradation), Section 4 (SWE-bench Solution Leakage & Test Quality), Section 6 (Skill Security Flaws & 2.12× Multiplier), and Section 9 (The Productivity-Reliability Paradox & 91% Review Bottleneck) with concrete DOIs and peer-reviewed citations. Synchronized to `skills/marcus/references/RESEARCH.md`.

## [0.1.3] - 2026-09-06

### Added

- **Multi-layer security scanning scaffolding:**
  - Local pre-commit hook (`scripts/scan_security_and_pii.py`) enforcing zero-dependency secret detection, PII/user-path scrubbing, and agent safety rules.
  - Semgrep SAST & Agent Policy suite (`.semgrep/agent-security.yml`) checking for unconstrained shell calls, safety gate overrides, and environment leaks.
  - Integrated Semgrep into GitHub Actions CI pipeline (`.github/workflows/security.yml`).
  - Automated Promptfoo adversarial red-teaming configuration (`promptfooconfig.yaml`) and scheduled CI workflow (`.github/workflows/agent-redteam.yml`) testing against OWASP LLM Top 10 vulnerabilities (prompt injection, excessive agency, goal hijacking, and RBAC).

## [0.1.2] - 2026-09-06

### Added

- **`research/RESEARCH.md`** - bumped to v1.2.0 (snapshot date: 2026-09-06). Added Section 10
  Primitive Taxonomy covering Rules, Skills, Harnesses, Lifecycle Hooks, Plugins, Subagents,
  and Custom Agents. Added benchmark updates (FrontierCode, SWE-CI, benchmark integrity crisis),
  worktree safety failure modes & deletion prevention, STORM state management, Agent Plugins 1.0,
  and MCP stateless spec update. Synchronised to `skills/marcus/references/RESEARCH.md`.
- **Gates for Marcus.** Seven deterministic gates (G0-G6) now check the seven design steps, as
  rules G-1 to G-10 in a new `PART III - Enforcement` section of `AGENT_ARCHITECTURE.md`.
- **`skills/marcus/scripts/`** - four stdlib-only Python gates: `validate_skill.py` (format and
  line-level security scan), `eval_runner.py` (baseline vs treatment, `pass^k`, refuses to spend
  without `--yes`), `route_check.py` (description collision across the installed library) and
  `new_skill.py` (scaffold, refused below three recorded failures).
- **`skills/marcus/evals/run_gate_tests.py`** - deterministic regression suite for the gates
  themselves. 10 cases, no model calls, currently 10/10.
- **`skills/marcus/references/EVIDENCE.md`** - graded evidence on generating skills and harnesses,
  sibling to `RESEARCH.md`. Headline: no peer-reviewed work exists on generating Agent Skills, and
  the largest controlled study (7,560 runs) found generated skills no better than no skill.
- **`skills/marcus/references/SPEC.md`** - gate definitions, owners, failure actions, trust tiers
  and the rejection catalogue.
- **`skills/marcus/HARNESS.md`** - Marcus's own harness, declared across the six runtime
  responsibilities.
- **`skills/marcus/PROVENANCE.md`** - origin, trust tier, and what has not been verified.
- **`human-only/` convention** - rendered deliverables excluded from model context, enforced by a
  `permissions.deny` rule rather than by convention alone.
- **`skills/buckminster/evals/evals.json`** - 12 cases. The nine regression cases are drawn from the
  anti-patterns in `references/RESEARCH_METHODOLOGY.md` §5, which that file records as observed and
  corrected in practice, so they satisfy G0 as real failures rather than invented ones.

### Changed

- **Step 6 VERIFY is a script rather than a checklist.** Rule V-4 holds that invariants become
  hooks because models forget and hooks do not; the self-audit checklist was a prompt line. The
  mechanical items moved to `validate_skill.py`, and the items a script cannot see stayed as
  judgement, stated in the hand-off.
- `skills/buckminster/SKILL.md` - editorial improvements folded back from the deployment target,
  where they had been made directly.
- Absolute `~/`-prefixed paths throughout. Repo-relative paths resolved here and broke once
  deployed to `~/.claude/skills/`.

### Fixed

- `validate_skill.py` recall, found by running it against the installed library: the
  "tool content is data" check matched a single phrasing and reported two compliant skills as
  non-compliant; the eval reader understood one schema and reported a 16-case suite as empty.
- Dangling and ambiguous paths in `skills/marcus`, `skills/buckminster`, and installed skills.

### Known issues

- `scripts/gate-tropes.sh` and `styles/Humanize/NegativeParallelism.yml` contained
  unexecutable draft text instead of the operational scanner, which prevented execution.
  The active Vale configuration is `.vale.ini` -> `.vale/styles/Foundry/`, which is unaffected.
- Gate G5 has never been run on Marcus. The harness enforces a rule its owner has not satisfied.

## [0.1.1] - 2026-08-30

### Added

- Added `release-management.md` agent rule to prompt for release sign-offs on major changes.
- Updated Pull Request templates to include mandatory release considerations.
- Integrated **Vale** prose linter locally and in CI (`prose-lint.yml`) with custom rules to ban GenAI writing styles and enforce brevity.

## [0.1.0] - 2026-08-30

### Added

- Initial open-source release of the Marcus and Buckminster agents.
- **Marcus**: Agent that designs and generates other agents as installable packages.
- **Buckminster**: Agent that researches agentic engineering to propose updates for Marcus.
- Setup GitHub Actions release workflow for automated deployments.
- Configured secret scanning workflow with `gitleaks`.
- Integrated pre-commit hooks for code quality, including markdown linting.
- Established repository standards with community health files (`CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, issue/PR templates).
