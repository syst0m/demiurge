# Skill Bundles

A bundle is a manifest (`bundles/<name>/bundle.json`) naming skills. Skill bodies are never copied; each harness gets symlinks (or copies where symlinks are unavailable) into the skill library.

## The bundles

Seven manifests live in `bundles/`:

| Bundle | Skills |
| --- | --- |
| `agent-engineering` | marcus, niccolo, imhotep, skill-creator, agent-skills-release, autoskill, find-skills, arbor, rhadamanthus |
|| `baseline-coding` | code-review-and-quality, concise-commit-gate, github-pr-workflow, github-issue-to-pr, requesting-code-review, test-driven-development, systematic-debugging, simplify-code, dead-code-removal, plan, spike, setup-pre-commit, changelog-automation, secret-scanning, handoff |
| `infosec-governance` | secret-scanning, github-auth, fleet-auditor, analytical-method-validation, experimental-design |
| `personal-writing` | my-writing-style, humanize, unsloppify |
| `writing` | writing-for-agents, caveman, i-have-adhd, writing-clearly-and-concisely |
| `research-writing` | arxiv, paper-lookup, literature-review, research-lookup, citation-management, grounded-citations, scientific-writing, venue-templates, markdown-mermaid-writing, baoyu-format-markdown |

`baseline-coding` declares `"hooks": true`, so the materializer registers the testing-matrix gate with every harness it installs into.

## Materializer: scripts/sync_bundles.py

The private `agent-skills` repo owns the materializer. `scripts/sync_bundles.py` in this repo forwards to `agent-skills/scripts/sync_bundles.py` and passes this checkout as the project. `agent-skills/docs/SKILL_BUNDLES.md` describes the targets, the guards, the plugin statuses and the `enabledPlugins` write.

```
python scripts/sync_bundles.py --check        # report drift, write nothing
python scripts/sync_bundles.py --bundle baseline-coding --apply
python scripts/sync_bundles.py --bundle writing --project ~/code/app --apply
python scripts/sync_bundles.py --scope global --apply
python scripts/sync_bundles.py --profile ../agent-skills/profiles/global.json --scope global --apply
```

The forwarder behaves as follows:

- It finds `agent-skills` through `$DEMIURGE_AGENT_SKILLS`, then the `agent-skills` folder next to the main checkout. It searches no fixed path. A clone without that neighbour needs the variable.
- It passes every argument through. A `--project` from the caller wins.
- It returns the exit code of the canonical script: 0 clean, 1 drift or refused, 2 usage error.
- Without an `agent-skills` checkout, a check prints a NOTE and exits 0, and `--apply` exits 2. Public CI takes the NOTE path, so it checks no bundle.

Use an `agent-skills` checkout at version 1.73.0 or later. The `bundle-parity` hook passes `--commit-gate`, which first exists in 1.73.0. An older checkout exits 2 on that flag and blocks every commit.

`scripts/plugin_registry.py` is a copy of the `agent-skills` original, for `check_harness_parity.py` and `sync-skills.sh`. `scripts/test_sync_bundles.py` fails when the two differ and an `agent-skills` checkout is present. Change the original first, then copy it here.

## Gate: scripts/testing_matrix_gate.py

Blocking gate: a source change with no corresponding test change is not a complete task.

Reads the working tree (staged, unstaged, untracked), separates source from test files, and exits 1 when source changed without tests. Segment-based test detection (`test_*.py`, `*_test.py`, directories named `test`/`tests`/`spec`/`specs`) — no substring matching, so `testing_matrix_gate.py` itself is never mistaken for a test.

CI wiring:

- .agents/local-ci.json test command runs sync_bundles.py --bundle baseline-coding --check
- pre-commit bundle-parity hook runs sync_bundles.py --bundle baseline-coding --commit-gate
- .claude/settings.json registers two Stop hooks. One calls testing_matrix_gate.py --json --hook-format claude-code. The other calls ledger_hook.py --event stop

## What's still pending

- scripts/sync-skills.sh still exists as a separate deploy script; it no longer writes into agent-skills/skills, but it has not been reworked into the bundle materializer.
- check_harness_parity.py has not been extended to cover Hermes or to ignore __pycache__.
- sync_agent_skills.ps1's copy-back path (in the agent-skills repo) has not been removed.

## Personal bundles vs public bundles

demiurge/bundles/ is public — it is published to GitHub with every release. It contains only bundles safe to publish. private-skill is __not__ among them and must never be added.

Personal bundles live in a separate directory outside this repo (for example ~/bundles/personal/). The materializer's --bundles-dir flag selects the manifest directory:

```
# Default bundles_dir = agent-skills/bundles/
python scripts/sync_bundles.py --bundle baseline-coding --apply

# Personal bundles (never published)
python scripts/sync_bundles.py --bundles-dir ~/bundles/personal --bundle private-skill --apply
```

The two directories are never mixed. --bundles-dir points at exactly one directory, so a personal bundle cannot leak into the public set by mistake. The --check command reports drift for whichever --bundles-dir is active, without writing anything.

Rule: if it is personal, it never goes in demiurge/bundles/. If it is public, it goes in demiurge/bundles/ and nowhere else.
