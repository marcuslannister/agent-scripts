# agent-scripts — project rules

Project-scoped file. The shared global rules live in `global/` (README, "Agent Instructions"; ADR-0013), and the own skills in `other-skills/marcus/` (ADR-0014); repo-specific config goes in this file.

After you edit `global/AGENTS.md` or `global/rules/`, run `global/bin/build-codex-instructions.sh`. Codex and Pi read the generated `global/AGENTS.codex.md`, and `agent-tooling/verify.sh` fails when it is stale.

## Agent skills

### Issue tracker

Issues live in GitHub Issues (marcuslannister/agent-scripts) via the `gh` CLI; external PRs are not a triage surface. See `docs/agents/issue-tracker.md`.

### Triage labels

Default vocabulary (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` + `docs/adr/` at the repo root. See `docs/agents/domain.md`.

## Shell snippets in scripts and skills

Agents run shell snippets in bash. Write every shell snippet in scripts, `SKILL.md` files, and docs in bash. Do not use zsh-only syntax, such as `print`, `${var:h}`, `${var:t}`, glob qualifiers (`*(N)`), or `=(...)` process substitution (bash arrays `x=(...)` are fine). Use `printf`, `dirname`, and `basename` instead. A file with a `#!/bin/zsh` shebang is the only exception.

## Plugin & skill update rules

Root policy: each CLI reads exactly one skills root. Claude Code reads only `~/.claude/skills`; Codex reads only `~/.agents/skills`. `agent-tooling/update-skill-topology.sh` (acquire: network → tracked `other-skills/` staging) and `agent-tooling/sync-skill-surfaces.sh` (distribute: staging → both roots, offline, owns the matrix) reconcile both roots as marker-owned, matrix-selected per-skill copies (ADR-0005/0009). Native plugins are user-managed per-machine state; `agent-tooling/update-plugins.sh` refreshes them best-effort and never fails a run (ADR-0009). Never create a whole-tree skills symlink or a `~/.codex/skills` symlink.

Destination principle: every `Type: skill` row in `agent-tooling/skills-matrix.md` independently selects Claude and Codex copies. `Type: plugin` rows are report-only. `skills/` holds the skills of the upstream repo (`steipete/agent-scripts`), and `codex-skills/` holds Codex-only skills. The own skills live in `other-skills/marcus/` (ADR-0014); foreign skill inventories stage tracked under `other-skills/` before selection. `agent-tooling/sources.json` is the one list of skill-bearing sources.

1. Ships both Claude Code and Codex plugins (Waza) → each CLI's native plugin marketplace commands, run by the operator and refreshed best-effort by `update-plugins.sh`; no entries in `skills/`.
2. Ships a Claude Code plugin but no Codex plugin (visual-explainer) → Claude via plugin; Codex via a tracked staged copy under `other-skills/`, distributed by `sync-skill-surfaces.sh`; no entries in `skills/`.
3. npx-only skill repos (mattpocock/skills) → stage tracked under `other-skills/` for matrix-selected Codex copies; Claude uses its separate plugin source; never track them in `skills/`.
4. Source-only skill repos (khazix-skills, anthropics/skills) and well-known sites (metrix.bar, via `wellKnown` in `sources.json`) → stage tracked under `other-skills/`, then distribute selected copies into each destination surface — never symlinks.
