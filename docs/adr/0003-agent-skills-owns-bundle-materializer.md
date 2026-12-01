# 0003: `agent-skills` owns the bundle materializer

**Context.** A bundle is a named set of skills, and the materializer (`sync_bundles.py`) installs a bundle into each harness. `demiurge` and `agent-skills` each held a copy of it, and the copies diverged. Only the `demiurge` copy turned on plugins. Only the `agent-skills` copy skipped Hermes library skills and refused links that leave the repository. A session on 2026-11-28 read the older copy and gave a wrong diagnosis. The bundles, the skill library and the plugin registry live in `agent-skills`. `demiurge` is public and `agent-skills` is private.

**Decision.** `agent-skills/scripts/sync_bundles.py` is the one implementation. `demiurge/scripts/sync_bundles.py` forwards to it and passes `demiurge` as the project. The forwarder finds `agent-skills` through `$DEMIURGE_AGENT_SKILLS`, then in the folder next to the main checkout. It searches no fixed path. `scripts/plugin_registry.py` stays in `demiurge` as a copy, and a test compares it with the original.

**Considered and rejected.**

- `demiurge` owns the script. Its bundles, library and registry would stay in the other repository.
- Two copies, kept in step by hand. They had already diverged.
- A fixed last fallback such as `C:/code/agent-skills`. The forwarder tests then found the real checkout and failed on `main`.

**Consequences.** Public CI cannot read `agent-skills`. There a check prints a NOTE, exits 0 and checks no bundle. `--apply` exits 2 without a checkout. A clone that has no `agent-skills` neighbour needs the environment variable. A change to the registry code goes to `agent-skills` first, and the comparison test runs only where a checkout exists.
