# Agent Scripts

Shared agent instructions, skills, and small portable helpers for Peter's local workspaces.

This repo is the canonical place for:
- `global/`: the global agent rules, the generated Codex file, and the pointer setup scripts and their tests (ADR-0013). The own skills are in `other-skills/marcus/` (ADR-0014)
- `agent-tooling/`: code-agent and skill update machinery — matrix generator, staging acquire, surface distribute, verify/validate gates, `skill-authors.json`, `sources.json` (the one tracked list of skill-bearing sources), `skills-matrix.md`
- repository root: upstream-complete overlay of `steipete/agent-scripts:main`; every recorded upstream path remains present while local additions and modifications coexist
- `skills/`: exact tracked mirror of `steipete/agent-scripts:main`
- `other-skills/`: owner-grouped tracked holding area for foreign skills; each source dir carries `.source.json` provenance
- `codex-skills/`: repo-owned Codex-only authoring source
- `scripts/`: dependency-light personal helpers used across projects
- `hooks/`: local guardrails such as skill validation

## Skills

Skills are the main routing layer. Each `skills/<name>/SKILL.md` or `codex-skills/<name>/SKILL.md` has YAML front matter:

```yaml
---
name: skill-name
description: "Short generic trigger phrase."
---
```

Rules:
- Keep descriptions short and generic; optimize for routing, not documentation.
- Keep skill bodies terse and operational.
- Prefer helper scripts under `skills/<name>/scripts/` when a workflow has repeatable commands.
- Validate after edits: `agent-tooling/validate-skills`.
- Quote `description` in front matter.

Global discovery — one skills root per CLI:
- Claude Code: `~/.claude/skills` only; `agent-tooling/update-skill-topology.sh` acquires upstream inventories into tracked staging; `agent-tooling/sync-skill-surfaces.sh` distributes matrix-selected, marker-owned copies offline. Native plugins are user-managed per-machine state refreshed best-effort by `agent-tooling/update-plugins.sh` (ADR-0009).
- Codex: `~/.agents/skills` only; the same matrix selects every `Type: skill` row independently for Claude and Codex. `Type: plugin` rows remain report-only.
- The old `~/.codex/skills` root is legacy. Distribute migrates every non-system entry into collision-safe timestamped backups and verifies that only Codex's `.system` entry may remain.
- Evidence note: `C:\Users\<user>\.codex\skills-migrated-20260707-091501` was the local backup that shaped the migration tests (legacy skill dirs plus plain pointer files). It is documentation evidence only; scripts and tests must synthesize their own fixtures instead of depending on that path.
- Recovery from migrated backups: `docs/codex-skill-backup-recovery.md`. Upstream mirror rollback: `docs/upstream-skills-mirror-rollback.md`.

Tracked `skills/` content mirrors `steipete/agent-scripts:main` exactly, including upstream-owned symlinks. Tracked mirror names win source collisions. Source-only and npx-only inventories stage under tracked `other-skills/<owner>/` (no per-skill copy markers; provenance in `.source.json`), never directly in an agent surface.

## Agent Instructions

`global/` holds the global rules for every agent session on every PC (ADR-0013). This repo's own project rules stay in `CLAUDE.md`.

- `global/AGENTS.md`: the global rules. `~/.claude/CLAUDE.md` points to it.
- `global/rules/`: the topic rules. `~/.claude/agent-rules` points to this folder (not `~/.claude/rules`, which Claude Code loads in full at startup).
- `global/AGENTS.codex.md`: `AGENTS.md` with every rule inlined, except `rules/handoff.md`: only the Claude Code context-handoff hook reads that file, and Codex and Pi have no such hook. It is tracked and generated. `~/.codex/AGENTS.md`, `~/.pi/agent/AGENTS.md`, and `~/.gemini/config/AGENTS.md` (agy) point to it, because none of these CLIs expands the `@` imports (ADR-0010, ADR-0012). After you edit `AGENTS.md` or `rules/`, run `global/bin/build-codex-instructions.sh`. A stale artifact fails `global/tests/` and `agent-tooling/verify.sh`.
- `global/bin/setup-agent-instructions.sh` creates the four pointers, and the agy pointer `~/.gemini/config/AGENTS.md`, on a new Mac or Linux machine, with relative links where `realpath --relative-to` works. `global/bin/setup-agent-instructions.ps1` does the same on Windows, with the same relative targets. It needs PowerShell 7.1 or newer, because Windows PowerShell 5.1 makes every target absolute (an absolute target puts the Windows user name into the link) and 7.0 cannot make a relative link to a folder. It stops before any change when a pointer has no relative target (another drive). Both keep a foreign link. On a machine whose `~/.claude`, `~/.codex`, and `~/.pi` are the settings repos, the four links are tracked there and a pull changes them (ADR-0013).
- `global/bin/setup-jev.sh` sets up jev-code with OpenCode Zen on a machine. Copy the key first (macOS), or paste it when asked. Run it in a local terminal on a Mac.
- `global/bin/check-anvil-names` checks the Anvil MCP tool names in the rules and skills against `global/bin/anvil-tools.txt`.
- `global/bin/check-agent-setup.sh` checks Git link support, the current session's link privilege, and the four instruction pointers. Run it with `--preflight` before a pull to check only Git and link privilege. It runs in Git Bash on Windows, macOS, and Linux.

## Helpers

`agent-tooling/sync-upstream-overlay.sh`
- Public upstream sync command. Requires a clean worktree, fetches and merges `steipete/agent-scripts:main`, restores upstream paths deleted by local history, and records the verified source commit without overwriting local additions or committed modifications.
- `--check` is offline. It verifies that the recorded commit is in local Git history and that every path in that commit remains present, except paths in the manifest's `excluded` list.

`agent-tooling/update-all.sh` — the one command on the main machine
- Five ordered steps: `update-agents.sh`, `update-plugins.sh`, `update-skill-topology.sh` (acquire), `generate-skills-matrix.sh`, then `sync-skill-surfaces.sh` (distribute).
- Ends with the same best-effort Antigravity step as `update-local.sh`: it runs `~/Projects/antigravity-settings/install.sh`, or skips when the clone folder is missing. A failure, or a clone without an executable `install.sh`, shows as `✗ antigravity settings` and does not fail the run or the ship.
- No fail-fast; prints a `✓`/`✗` summary and exits non-zero if any ordered step failed (the best-effort steps are the exception).
- Ships by default: requires a clean worktree, pulls first, validates the update, adds an Unreleased changelog entry, commits the refresh, pushes, pulls with fast-forward only, and verifies the final worktree state. `--no-ship` runs the update steps only.

`agent-tooling/update-local.sh` — the one command on every other machine
- Fast-forward pulls the repo, then three ordered steps: `update-agents.sh`, `update-plugins.sh`, then `sync-skill-surfaces.sh` (distribute). No staging acquire and no matrix refresh; this machine distributes already-committed staging.
- Runs on macOS and on Windows under Git Bash. Windows needs `jq` and `rg` on PATH once.
- Ends with a best-effort step that runs `~/Projects/antigravity-settings/install.sh` (links `~/.gemini/antigravity-cli`, registers the hooks plugin and the shared skills root, refreshes the `agy` plugins). A machine without that clone folder skips it; a clone without an executable `install.sh` shows `✗`. Neither updater clones or pulls `antigravity-settings` (the same as `codex-settings`).
- No fail-fast; prints a `✓`/`✗` summary and exits non-zero if any ordered step failed (the best-effort steps are the exception).

`agent-tooling/update-plugins.sh`
- Best-effort native plugin refresh on every machine: runs the native `claude`/`codex` update commands for each plugin source in `sources.json`, skips marketplaces marked `"codexUpgrade": "manual"` (ADR-0007), reports each failure in one line, and never fails the run.
- It never installs a plugin and never repairs a registry. First-time installs are native commands you run once; a desynced Codex registry is `agent-tooling/repair-codex-registry.sh`.

`agent-tooling/verify.sh`
- Single local/CI verifier: upstream-overlay completeness, skill validation, Bash syntax, topology cutover policy, updater/copy regressions, the `global/tests/` regressions, Bash maintainer policy, browser helper tests/runtime smoke, and video-downloader smoke checks; the maintainer policy path does not require Ruby.
- Missing tools or installed dependencies fail early with setup guidance.

`agent-tooling/update-skill-topology.sh` / `agent-tooling/sync-skill-surfaces.sh`
- Both commands are Bash and neither invokes nor requires Node. Browser-helper verification keeps its unrelated Node requirement.
- Acquire (`update-skill-topology.sh`) refreshes one cached shallow clone per source under `~/.cache/agent-scripts/source-clones/`, mirrors complete foreign inventories into tracked `other-skills/` staging with `.source.json` provenance, and removes staged skills that left upstream. A source with `wellKnown` (a site origin publishing `/.well-known/agent-skills/index.json`) is fetched with digest verification instead of cloned; both `skill-md` and `archive` entries work, so scripts, references, and assets are staged too (never run). It is selection-blind, never manages agent surfaces, and runs no native plugin commands (ADR-0009). `--check` previews staging drift and writes nothing at all, including under `HOME`.
- Distribute (`sync-skill-surfaces.sh`) is fully offline and matrix-owned. It resolves selected names from tracked repo and staging content, reconciles both surfaces under one marker owner, adopts known pre-cutover agent-scripts owners, removes owned unselected copies, preserves and reports foreign entries, and reads only the matrix and tracked content.
- Both print their result plus per-skill actions, keep diagnostics on standard error, and support `--check` for a non-mutating preview or `--json` for one JSON document. Acquire exit codes are `0` reconciled/check-clean, `1` drift or staging failure, `2` invalid usage or sources list, `3` decision required (unexpected skills-lock entries), and `130` interrupted. Distribute uses `0` for reconciled/check-clean, `1` for drift or reconciliation failure, `2` for invalid usage or matrix, and `130` for interruption.
- Plugin sources (such as mattpocock-skills and ponytail) carry only a `plugin` block in `sources.json`, read by `update-plugins.sh`, `repair-codex-registry.sh`, and matrix reporting. `Type: plugin` matrix rows stay report-only. Tooling never substitutes a surface copy for a broken plugin.
- The matrix currently selects most Matt skills for both surfaces, with `code-review` Codex-only because Claude supplies that built-in. Unknown npx lock sources return decision-required; known legacy npx lock entries also require an explicit decision and remain byte-identical.
- Exit `3` from acquire means a skills-lock entry needs an explicit decision; the lock is never mutated. Inspect `--json` decisions, act deliberately, then rerun.

`agent-tooling/update-agents.sh`
- Updates the agent CLIs: `claude update` (native), `npm install -g @openai/codex`, and `pi update` plus `pi update --extensions`; installs a missing Pi with its native installer. Antigravity (`agy`) has no update command and updates itself, so the script installs a missing `agy` with its native installer and otherwise only prints the version. On Windows the step skips `agy` and Pi: it neither installs nor updates Pi there.
- Tries all installed CLIs even if one fails.

Removed public commands: `update-repo-skills.sh`, `update-cc-plugins.sh`, `update-cli-skills.sh`, `update-waza.sh`, `update-claude-mem.sh`, `update-mattpocock-skills.sh`, `update-visual-explainer.sh`, `update-khazix-skills.sh`, `update-anthropic-skills.sh`, and `repair-claude-mem-marker.sh`. No aliases or shims. `scripts/sync-skills` is a retired stub kept only for upstream-path completeness (ADR-0008/0009).

Topology authoring:
- Run `agent-tooling/sync-upstream-overlay.sh` to merge the latest upstream root and restore every upstream path before local topology updates.
- Refresh tracked `skills/` from the upstream `steipete/agent-scripts:main` mirror; do not add fork-only content there. Mirrored skills default to Claude.
- Put repo-owned Codex-only skills under `codex-skills/`; they default to Codex.
- Select Claude/Codex destinations by editing `Y`/`N` on `Type: skill` rows in `agent-tooling/skills-matrix.md`; the sources list has no distribution overrides.
- Review newly appended skill rows and change `N/N` only when the skill should reach a surface. Selected rows that no longer resolve fail loudly; unselected rows do not block reconciliation. Plugin rows and their destination cells are report-only.
- For an external skill-bearing source, add exactly one `agent-tooling/sources.json` entry: `id`, `classification`, `repo` (or `wellKnown` for a site that publishes `/.well-known/agent-skills/index.json` and has no git repo; source-only and staged), plus `subroot`/`staging`/`discovery` for staged sources or a `plugin` block for plugin sources. Stage source-only and npx-only inventories under the matching `other-skills/<owner>/`; never write them directly into `skills/`. Never add another public updater.
- Preview upstream/staging drift with `agent-tooling/update-skill-topology.sh --check`; run it to acquire. Regenerate `agent-tooling/skills-matrix.md` to append new skills without changing selections, then preview surfaces offline with `agent-tooling/sync-skill-surfaces.sh --check`. Run `agent-tooling/verify.sh` before commit.

`agent-tooling/validate-skills`
- Checks every repo-owned `skills/*/SKILL.md` and `codex-skills/*/SKILL.md`.
- Verifies YAML front matter plus required `name` and `description`.
- Runs from `hooks/pre-commit`, but only in this checkout.
- Requires Python 3 with PyYAML (`pip install pyyaml`; add `--break-system-packages` on an externally-managed Python).

`hooks/dispatch` and `agent-tooling/check-privacy`
- The privacy guard (ADR-0011). Every hook name in `hooks/` links to the dispatcher. It runs the guard, then the repo's own `.git/hooks/<name>`.
- Enabled for all repos by `core.hooksPath = ~/Projects/agent-scripts/hooks` in the dotfiles `.gitconfig`.
- Blocks added lines and commit messages that hold a home path, a non-`noreply` email, or a `gitleaks` finding. Path globs in a repo's `.privacy-allow` are skipped.

`scripts/docs-list.ts`
- Walks `docs/`.
- Enforces `summary` and `read_when` front matter.
- Prints onboarding summaries for repos that wire it in.

`scripts/browser-tools.ts`
- Standalone Chrome DevTools helper.
- Common commands: `start --profile`, `nav <url>`, `eval '<js>'`, `screenshot`, `console`, `network`, `search --content "<query>"`, `content <url>`, `inspect`, `kill --all --force`.
- Requires Node.js 22.18 or newer; run with `node scripts/browser-tools.ts --help`.

`scripts/win-run`
- Runs a PowerShell script on a Windows host over SSH: `win-run <host> <script.ps1> [timeout-seconds]`.
- Writes the output to a file on the host first, so a child process can't hang the SSH session, and a timeout still shows the output.
- To get code onto the host, push a work branch and `git fetch` it there, instead of copying patches.

## Syncing

Treat this repo as canonical for portable helper scripts. The shared agent rules live in `global/`.

When syncing downstream repos:
- Pull latest here first.
- Copy helper changes both directions only when the helper is meant to stay byte-identical.
- Keep scripts dependency-free and portable; no repo-specific imports or path aliases.

For submodules, repeat the pointer check inside each subrepo, push those changes, then bump submodule SHAs in the parent repo.
