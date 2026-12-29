---
summary: Timeline of guardrail helper changes mirrored from Sweetistics and related repos.
---

# Changelog

## Unreleased

- Refreshed staged third-party skills (smarzban 9eabd31) and regenerated the selection-preserving skills matrix.

- Refreshed staged third-party skills (khazix ccc441b, matt 558baad, smarzban 1162f47) and regenerated the selection-preserving skills matrix.

- `update-plugins`: pass the lean hooks a `/` path, so they find `lib.sh` on Windows.

- `update-plugins`: skip the Claude marketplace update for a plugin that is not installed, so a machine without `jev-code` shows no failure. The skip message now also gives the command that adds the marketplace.

- `update-plugins`: warn when the Claude plugin list has an unexpected format, instead of reporting every plugin as not installed.

- Fixed a flaky `repair-codex-registry` test: only its timeout case keeps the 1 s limit, so the other cases no longer fail when the checks run in parallel.

- Added `global/bin/setup-jev.sh`: one command that sets up jev-code with OpenCode Zen on a machine.

- Added the `jev` skill from `FrancoisChastel/jev-code`: Claude Code uses the plugin; Codex uses the copy staged in `other-skills/francoischastel/`.

- `herdr-coordinator`: after a rework, give the reviewer a rework-only delta diff as the scope and the full base diff as context only, and apply the review size rules to the delta.

- `global/AGENTS.md`: send independent tool calls in one turn, and chain dependent shell commands in one call.

- Refreshed staged third-party skills (addyosmani 702dac3, anthropics 719bc4d, matt 688f28b, smarzban 0b5de63) and regenerated the selection-preserving skills matrix.

- `herdr-coordinator`: tighten `dispatch.sh` polling defaults from `3 s` (`10` tries) to `1 s` (`30` tries) with check-before-sleep and a final check after all 30 intervals, exit 1 if readiness never reaches `idle` or `done`, guard `--resend` against resumed work before reading lingering dialog text, and test real defaults and sleep counts in `test-dispatch.sh`.

- `herdr-coordinator`: split `SKILL.md` into an 18.8 KB core skeleton and seven branch-triggered files under `references/` (`agent-selection.md`, `record-format.md`, `review.md`, `parallel.md`, `kanzo.md`, `handover.md`, `agents.md`) so `agy` no longer truncates the skill on load, add an Antigravity (`agy`) host section to `references/agents.md`, and update the skills matrix token count (`~11175` to `~4706`).

- `agent-cast`: select it for Codex, so Codex and `agy` get a manual-only copy in `~/.agents/skills`.

- Removed the `waza` and `visual-explainer` sources and the staged `other-skills/nicobailon/` copy. Installed plugins stay on each machine; the tooling does not refresh them now.

- `agent-tooling/tooling.py`: run `.cmd` and `.bat` tools under MSYS2 `python3` on Windows. The path of `cmd.exe` had a `/`, so it answered "The syntax of the command is incorrect": `update-local.sh` reported `codex update failed` and skipped the Codex plugin refresh.

- Refreshed tracked skills and regenerated the selection-preserving skills matrix.

- Refreshed tracked skills and regenerated the selection-preserving skills matrix.

- `herdr-coordinator`: choose each worker by role (plan, design, advisor, develop, ui-develop, core-develop, review, verify, chore, Worker) in place of the tiers. Codex `gpt-6.3-astra` high does plan, advisor, and core-develop; agy `gemini-helium-high` does verify. The coordinator does not ask which models to use, and asks the user to check a model that it cannot find. The advisor starts only for a hard decision, and the `review` role only when a result is uncertain after the bug review.

- `agent-tooling/`: consolidate the shell tooling scripts into `agent-tooling/tooling.py` behind thin Bash wrappers, retire unused `distribution-topology/lock.sh`, harden OS-backed topology locking, archive stream caps, tar-first archive detection, LF-only privacy checks, and symlink/containment guards, and make `build-codex-instructions.sh` swap output atomically.

- `verify.sh`, `tests/`, `global/tests/`: replace 20 Bash test scripts with parallel Python test suites (`tests/test_tooling.py`, `global/tests/test_global.py`), add 22 shrinking property tests (`tests/test_properties.py`) covering historical fix classes, and parallelize verification through `agent-tooling/verify_runner.py` (macOS 101.0 s -> 7.2 s, Windows `nuc8` 372.2 s -> 21.6 s).

- `herdr-coordinator`: reduce shell fork overhead in `dispatch.sh`, `wait-settled.sh`, and their self-tests while keeping Bash 3.2 compatibility and bounded Windows concurrency.

- GitHub rules: an `agent-scripts` ship skips local CI only when it only modifies `CHANGELOG.md`, `README.md`, `GLOSSARY.md`, or `docs/**/*.md`.

- GitHub rules: a repository has no CI by default; only `agent-scripts` and `emacs.d` have local CI, and `ship` runs only the shipped repository's CI or reports "shipped, no CI".

- `herdr-coordinator`: the bug reviewer (Codex, Pi, agy) uses the review skill chosen by diff size, `ponytail-review` or `code-review`, and reads the manual-only `code-review` by its path.

- Refreshed staged third-party skills (addyosmani 6d9652e, danyuchn d0840dc, matt 6634aff, smarzban 8a804d0) and regenerated the selection-preserving skills matrix.

- The skill topology policy and manual Codex plugin upgrades handle Windows `jq` line endings without requiring a newer version of `jq`. Both checks now fail if `jq` cannot read the sources list.

- `verify.sh`: run symlink fixtures with native links in Git Bash, keep Windows shims and runtime tools available in isolated tests, and skip permission tests only when the fixture does not enforce the requested mode.

- `check-anvil-names`: read the tool snapshot and Markdown as UTF-8 instead of using the machine locale.

- `update-codex-plugins.sh`: do not pass carriage returns from Windows `jq` to Codex marketplace commands.

- `test-skill-topology-policy` and its fixture read staging paths with LF line endings so Git Bash checks the actual directories on Windows.

- `global/rules/github.md`: local CI checks both `agent-scripts` and `emacs.d` on `x230` and `nuc8`, names the checkouts, and runs `nuc8` in a Git Bash login shell, which has `shasum` and the MSYS2 Python on `PATH`. Regenerate `global/AGENTS.codex.md`.

- Remove the last claude-mem names: the `repair-codex-registry.sh` comments and the plugin test fixtures now use a generic large plugin, and `context-audit` no longer names claude-mem hook entries.

- `sync-skill-surfaces-test.sh` and `update-skill-topology-acquire-test.sh` use `sha256sum` when it exists. Linux has no `shasum`, so `verify.sh` failed on `x230`.

- `CLAUDE.md`: the own skills live in `other-skills/marcus/` (ADR-0014). `skills/` holds the skills of the upstream repo, and `codex-skills/` holds Codex-only skills. The old line called `skills/` and `codex-skills/` the only repo-owned skill folders.

- `build-codex-instructions.sh` sorts the rule files in the C locale. Under `en_US.UTF-8` (Linux), `github.md` sorted before `git.md`, so `verify.sh` reported `AGENTS.codex.md` as stale.

- `global/rules/github.md`: GitHub CI is not used. `ship` and `fix ci` run local CI over `ssh` on `x230` (Linux) and `nuc8` (Windows 10): pull the checkout, then run the repository's tests. Regenerate `global/AGENTS.codex.md`.

- Rename `CONTEXT.md` to `GLOSSARY.md`, the current name that the Matt Pocock skills use. `global/AGENTS.md` now tells agents in all projects to read `GLOSSARY.md`.

- `herdr-coordinator`: worker summaries stay in the record folder and are not committed. The skill said in one place that records are not committed, and in three places that the summaries are. A RESULT line of a parallel task gives an absolute summary path, because its worktree does not hold the record.

- `anvil-advanced-ops`: remove the permission to use the built-in org tools. The next paragraph and `global/rules/tooling.md` say that these tools are off.

- `global/AGENTS.md`: remove the Tools pointer, because Claude Code always imports `tooling.md`, and remove the note about generated Codex instructions, because the build strips that section. Agents no longer have a standing rule to review their diff, but they still mark each statement that they could not confirm. Regenerate `global/AGENTS.codex.md`. `context-audit`: remove the History section and an old token count.

- `global/bin/check-anvil-names`: look for the own skills in `other-skills/marcus/`. It failed after ADR-0014 moved them. Its test now also checks the real files, so `verify.sh` and CI find a stale tool name or a moved folder.

- `global/rules/tooling.md`: shorten from 6.4 KB to 2.4 KB. Keep the rules that an agent cannot find by itself, give a reason for most of them, and remove the step-by-step tool lists. Agents now run shell commands in `Bash`, not in Anvil `shell-run`, because permission rules check only `Bash`. Update `anvil-advanced-ops` to match, and regenerate `global/AGENTS.codex.md`.

- Refreshed staged third-party skills (danyuchn 3ff5599, matt 349eb10, smarzban 17be1cb) and regenerated the selection-preserving skills matrix.

- Refreshed staged third-party skills (matt 665a2d0) and regenerated the selection-preserving skills matrix. `setup-pre-commit` is now deselected for Codex, because `mattpocock/skills` dropped it and distribute stopped on the missing source.

- `agent-tooling/test-skill-topology-policy`: allow `update-codex-plugins.sh` as a public updater. ADR-0009 names it as the user-run helper for manual-upgrade Codex plugins, and the rename from `upgrade-codex-plugins.sh` made `verify.sh` fail, so `update-all.sh` could not ship.

- `herdr-coordinator`: the second review runs the repository's own reviewer agent for the language of the diff (for example `elisp-reviewer`) when the repository has one. A new paragraph in step 1 covers the review of a change that is already in the working tree (base `HEAD`, no task branch, rework by a new Standard worker, one-task rules in the task file). Step 1 gives a short `jq` form of `herdr agent list`.

- `agent-tooling/update-agents.sh` (run by `update-local.sh`): skip the Pi CLI step on Windows. It no longer installs a missing Pi or runs `pi update` there, as it already skips `agy`. `tests/update-agents-test.sh` covers an installed Pi and a missing Pi on Windows, and the install on Linux.

- Refreshed staged third-party skills (matt dc4eb4d) and regenerated the selection-preserving skills matrix.

- `global/rules/shell.md`, `tooling.md`, `docs/update-hook-repos-windows.md`: drop retired CLI-guard-hook notes now that Claude Code, Codex, Pi, and Antigravity all run without PreToolUse Bash guard hooks, update the `pi-settings` self-check command to `context-handoff/test.ts`, and regenerate `global/AGENTS.codex.md`.
- `herdr-coordinator`: add a "Parallel code tasks" section (one worktree and branch for each task, merge one at a time after acceptance, conflicts go back to the original agent, a verification task on the merged result, cleanup without force). Each task file lists the files that the worker can and must not change, and a worker that cannot continue ends its round with a `BLOCKED: <reason>` summary. When the split gives only one task, the coordinator says that it adds only the independent review, and recommends a single agent for a few steps or when the user does not need that review. Adapted from the `universal-swarm` gist.
- `herdr-coordinator`: choose the worker by tier, not by role: basic (Haiku), standard (Sonnet), advanced (Opus: research, design, hard problems, frontend), and expert (Fable, only when the user names it). The coordinator asks once in a session, not once for each role. The reviewer is now Codex `gpt-6.3-astra` with medium effort; the Pi fallback stays on `gpt-6.2-astra`, the newest Astra that Pi offers.
- `global/rules/tooling.md`, `shell.md`: route file disclosure, Elisp `sexp-*`, structured `data-*`, multi-file edits, `shell-run` compression, and `emacs-eval*` to Anvil by default when exposed, note zero-Bash-hook Claude Code vs CLI guard hooks, and regenerate `global/AGENTS.codex.md`.
- Add the `code-simplification` skill from `addyosmani/agent-skills` (only that folder is staged) for Claude Code and Codex, as manual-only.
- Refreshed staged third-party skills (khazix d7d6b2b, matt de544d8) and regenerated the selection-preserving skills matrix.

- `global/rules/tooling.md`, `shell.md`: add an explicit `mcp__anvil__*` vs `mcp__anvil-emacs-eval__*` server-prefix mapping and replace hook-based Git/curl redirect wording with direct zero-hook Anvil routing; regenerate `global/AGENTS.codex.md`.
- Refreshed staged third-party skills (matt 9169c92) and regenerated the selection-preserving skills matrix.

- `eli5`: move `eli5` to own skills (`other-skills/marcus/eli5/`) with `disable-model-invocation: true` and `agents/openai.yaml` (`policy.allow_implicit_invocation: false`), select it on the Codex surface (`skills-matrix.md`: `Codex = Y`), and drop `claude-community` foreign staging from `sources.json` and `other-skills/claude-community/` while keeping its Claude plugin entry.
- `sync-skill-surfaces.sh` (`distribute.sh`): add `agent-tooling/manual-only-skills.txt` (`code-review`, `herdr`, `metrix-bar`, matching Claude Code's `skillOverrides`) so distribute injects `disable-model-invocation: true` and `agents/openai.yaml` (`policy.allow_implicit_invocation: false`, preserving `interface:` fields) before hashing and installing, keeping `--check` clean and upstream staging untouched. Covered by `tests/sync-skill-surfaces-test.sh`.
- `update-plugins.sh`: add `agent-tooling/ponytail-lean-agy-pi.sh` to patch the four `ponytail` helper skills (`ponytail-gain`, `ponytail-help`, `ponytail-debt`, `ponytail-audit`) with `disable-model-invocation: true` in `agy` and Pi after plugin refresh; Codex is left untouched so its plugin hook trust hash stays valid. Covered by `tests/update-plugins-test.sh`.

- `sync-skill-surfaces.sh` (`distribute.sh`): preserve unselected foreign symlinks on a skill surface with a warning instead of aborting the Distribute phase, so OS-managed links (such as Omarchy's `omarchy-app`) do not block updates; symlinked surface roots remain refused before any writes, and a symlink colliding with a selected skill blocks that skill without unlinking it. Covered by `tests/sync-skill-surfaces-test.sh`.

- `herdr-coordinator`: every worker starts with the permission flag of its kind (`claude --permission-mode bypassPermissions`, `codex --dangerously-bypass-approvals-and-sandbox`, `pi --approve`, `agy --dangerously-skip-permissions`), the account default and reviewers included, because a permission prompt stops a worker until the coordinator sees it. The report says "same-vendor review" whenever the reviewer and the workers use the same vendor, also when the user chose it. Found in a run on a Gemini gateway account.

- `global/rules/github.md`: before a push to the default branch, check its last CI runs; while one is red, push only its fix or ask. A runner fault is rerun, not a block.
- `global/rules/github.md`: `ship` now checks CI with `gh run list --commit <full sha>` after the push and reports "shipped" only when every run is green (a short SHA lists no runs).
- Refreshed tracked skills and regenerated the selection-preserving skills matrix.

- Removed the `architect` skill (Method A), because `claude-code-settings` no longer has its `Explore`, `implementer`, and `reviewer` subagents. `herdr-coordinator` (Method B) is now the one team method (ADR-0015). In `herdr-coordinator`: the coordinator does small lookups itself (step 1); it asks the user once for each role in a session which kind and model to use, with the table value and the account default as options (step 3); the bug review comes from another vendor when possible, with Codex, then Pi, then a same-vendor review that the report names (step 7); the coordinator has no model pin, and a handover keeps the same model (steps 0 and 8); step 3 describes the `pi` and `agy` kinds; and step 5 reads the screen once, about one minute after a dispatch, because a worker that cannot use its model (HTTP 403, `Not logged in`, `No API key found`, `model is not supported`) shows as `done` and the monitor ends only after 10 minutes. `screen-strings.md` adds the agy 1.5.25 trust dialog, which `Do you trust` matches. Tested live: an agy worker on macOS to a RESULT line, and on Windows (nuc8) the Claude and Codex trust dialogs, the Codex hook review, a Claude worker with no `--model`, and the start errors of Claude, Codex, and Pi. `context-audit` no longer names the removed subagents, and `github.md` no longer has `ship` start a `reviewer` subagent review: the user starts a review when a change needs one.

- Refreshed staged third-party skills (anthropics c82f95b, herdrdev fc0f99a, matt 3e16bfa) and regenerated the selection-preserving skills matrix.

- `github.md`: removed the two rules that wait for CI after a push (the retry schedule, and the separate command for the CI wait), because most repos have no CI. Regenerated `global/AGENTS.codex.md`.

- `github.md`: after a push, list CI runs again at 30 s, 60 s, then 120 s and match the head SHA, because a filtered `gh run list` can lag. Regenerated `global/AGENTS.codex.md`.

- `global/bin/build-codex-instructions.sh`: strip Claude-Code-only `## Topic rules` and `## Always loaded` sections when building `global/AGENTS.codex.md` (with H1/H2 preservation tests in `global/tests/setup-agent-instructions-test.sh`), and gate Anvil/Kagi MCP tool instructions in `global/rules/tooling.md` and `global/rules/web.md` on runtime availability. Regenerated `global/AGENTS.codex.md`.

- `agent-tooling/check-privacy`: allowlist `@openssh.com` OpenSSH cipher/algorithm names in `ALLOW_EMAIL_RE` so legitimate SSH flags (such as `aes128-gcm@openssh.com`) do not trip `EMAIL_RE`; add pass/fail regression cases in `tests/check-privacy-test.sh`.

- Matrix: enabled `retro` (`mattpocock/skills`) on the Codex surface (Codex `Y`) so Codex and `agy` receive `~/.agents/skills/retro`.

- Refreshed staged third-party skills (danyuchn c5026c9, matt 58af1d7) and regenerated the selection-preserving skills matrix.

- Global `rules/github.md`: removed the stale Octopool shared-cache and real-token wording, kept `--json <fields>` for compact structured output (with `gh pr diff` and run logs as exceptions) and manual paging instead of `gh api --paginate`. Regenerated `global/AGENTS.codex.md`.

- Refreshed tracked skills and regenerated the selection-preserving skills matrix.

- `agent-tooling/verify.sh` runs the skill self-tests (`skills/*/scripts/test-*.sh`, `other-skills/marcus/*/test-*.sh`), so CI runs them too; `test-octopool-audit.sh` is macOS only and prints `SKIP` elsewhere. `test-wait-settled.sh` fails when the dialog regex differs between `wait-settled.sh` and `dispatch.sh`. The new `herdr-coordinator/screen-strings.md` lists the screen text that both scripts depend on, and where each string was seen. Both scripts now match the dialog text without case, so the Claude folder-trust option `Yes, I trust this folder` also matches (Claude Code 2.1.335 shows that dialog as `blocked`, so the state check already stopped it). `test-dispatch.sh` and `test-wait-settled.sh` now run under `/bin/bash` 3.2.

- `herdr-coordinator`: the monitor call is now `wait-settled.sh <agent name> <round> [timeout minutes]`, and it ends when the worker prints the RESULT line of that round, not after three `idle` checks, because a long task often pauses between steps. A worker ends its last reply with one line of the form `RESULT <agent name> round=<n> commit=<hash|none> summary=<path>`. The round number is there because the old line is still on the screen of a rework. New exit 5 means that the agent was idle for 10 minutes without the line (`WAIT_SETTLED_IDLE_MIN`), so read the screen; the 10 minutes do not run while the screen shows a running shell, monitor, or background agent. Exit 2 also covers a known dialog that Herdr shows as `idle`, for example the Codex startup hook review. A failed pane read never counts as a result or as idle time, and the monitor joins a reply line that the TUI wrapped. `WAIT_SETTLED_CHECKS` is removed, and a call in the old form reads its timeout as the round. `SKILL.md` steps 4 to 7 give the line, the round, and the new call.

- Global `AGENTS.md`: replies use `🔹` for top-level list items, not `■`, and `❓` for each item that asks the user for a decision. Regenerated `global/AGENTS.codex.md`.

- `herdr-coordinator` and `architect`: a reviewer also gets the nearest `AGENTS.md` of each changed folder as the coding standard, because a folder rule (for example the hook cost rule) applies to a diff that the task file does not cover. A new shared constraint in `herdr-coordinator`: a rework commit also updates the worker's changelog entry when it changes a number or a behavior that the entry states.

- `herdr-coordinator`: `dispatch.sh --resend <agent> "<prompt>"` sends the prompt again after the user answers a dialog that ate it. Both modes now return 0 only when the agent shows `working`, because the answer of `herdr agent prompt` can show an old `done` state, and a prompt that the agent did not take now gives exit 1. `test-dispatch.sh` has 4 new cases.

- Global rules: `ship` has a reviewer agent read new script logic first, pushes in a separate command from the CI wait (`github.md`), and web searches keep `extract_count` at 0 (`web.md`). Fixed the dead artifact privacy pointer in `git.md`. Regenerated `global/AGENTS.codex.md`.

- Refreshed staged third-party skills (anthropics 6e83444, claude-community 456db87, danyuchn b390edb, matt fe3b143) and regenerated the selection-preserving skills matrix.

- `global/bin/setup-agent-instructions.sh` links `~/.gemini/config/AGENTS.md` to `global/AGENTS.codex.md`, so the Antigravity CLI (agy) gets the global rules. agy reads global rules from `~/.gemini/config` and does not expand `@` imports. The Windows script and `check-agent-setup.sh` do not have this pointer.

- `tests/update-plugins-test.sh` unsets `NOWLEDGE_LEAN_CODEX` and `NMEM_FULL_CONTEXT` at the start. The dotfiles `.zshenv` now exports `NOWLEDGE_LEAN_CODEX=1` on Macs, and the default-run case failed with "default run patched the Codex plugin".

- Global `AGENTS.md`: replies use `■` for top-level list items and `•` for nested items, not `-` or `*`. Regenerated `global/AGENTS.codex.md`.

- `sources.json` marks the `ponytail` and `nowledge-mem` Codex plugins `"codexUpgrade": "manual"`, so the routine refresh no longer reinstalls them. Each reinstall could change the plugin hooks, and then Codex asked to approve them again. The new `agent-tooling/update-codex-plugins.sh` updates those plugins on demand. With `NOWLEDGE_LEAN_CODEX=1`, it reapplies the Nowledge Mem lean patch before the hook approval reminder. Routine updates apply the Nowledge Mem lean patch only to Pi.

- Refreshed staged third-party skills (matt bbadaa6) and regenerated the selection-preserving skills matrix.

- Refreshed tracked skills and regenerated the selection-preserving skills matrix.

- `architect` and `herdr-coordinator` end the final report with a question: does the user want to run `/mattpocock-skills:retro`? The agent cannot start `retro` itself, because the skill has `disable-model-invocation: true`.

- `generate-skills-matrix.sh` skips a Claude plugin cache version that has `.orphaned_at`, so an uninstalled plugin does not come back as a matrix row. Removed the `visual-explainer` and `waza:*` plugin rows. `tests/generate-skills-matrix-test.sh` covers the orphaned cache.

- Matrix: the `visual-explainer` skill no longer has a Codex copy (Codex `N`). The `waza` and `visual-explainer` plugins are uninstalled on the Macs; `update-plugins.sh` does not install them again.

- Refreshed tracked skills and regenerated the selection-preserving skills matrix.

- `update-local.sh` and `update-all.sh` run `~/Projects/antigravity-settings/install.sh` as a last best-effort step, so every machine applies the Antigravity CLI settings: the hooks plugin, the shared skills root, and a refresh of the `agy` plugins. A failure is one `✗ antigravity settings` line and does not change the exit code or stop the ship; a machine without the clone folder skips the step, but a clone without an executable `install.sh` gives the `✗` line, not a skip. Neither script clones or pulls the repo, the same as `codex-settings`. `tests/update-local-test.sh` and `tests/update-all-test.sh` cover the missing folder, the missing `install.sh`, the passing, and the failing cases and keep `HOME` isolated.

- `update-agents.sh` skips the Antigravity CLI step on Windows, so a PC without `agy` no longer fails the "agent CLIs" step.

- `context-audit`: the note on `agents/openai.yaml` no longer names the deleted `install-skills.sh`.

- Own skills: moved `global/skills/` to `other-skills/marcus/` (ADR-0014). The matrix selects them (Y/Y), and distribute copies them with markers, so the "unmarked" warning is gone. Deleted `global/bin/install-skills.sh`, its test, the "own skills" step of `update-all.sh` and `update-local.sh`, and check 4 of `check-agent-setup.sh`. `architect` and `context-audit` now keep `agents/openai.yaml` in the source.

- `update-plugins.sh` and `repair-codex-registry.sh` run `codex plugin list --json -c features.remote_plugin=false`. With remote plugins on, Codex 0.172.0 hung on the remote marketplace fetch, so the 60 s timeout skipped the Codex plugin refresh on every Mac. `sources.json` lists only local marketplaces, and older Codex ignores the unknown key.

- `global/AGENTS.md`: replies start with the main point and use an indented hierarchy of lists, where each outer level states the result of the text below it. The format applies to replies only, not to files. Removed the rule that limited bullets to lists, checklists, and comparisons.

- Refreshed staged third-party skills (matt 6f7f783, nicobailon 916b212) and regenerated the selection-preserving skills matrix.

- `agent-tooling/lib-staging.sh`: keep a staged `.source.json` when its upstream did not change (same repo and commit, or same origin and digests), so a re-run of `update-all.sh` leaves no `syncedAt`-only diff that fails the next clean-worktree check. The acquire test checks that an old `syncedAt` stays.

- Refreshed staged third-party skills (anthropics e4bb5d9, claude-community 24479d5, danyuchn d714e53, herdrdev e8d7d97, humanlayer 4d69d20, khazix 76fc0f8, matt d653911, nicobailon e49079f, smarzban d5b1e7f) and regenerated the selection-preserving skills matrix.

- Add the manual-only `/context-audit` skill in `global/skills/`: steps to measure and cut the startup context of Claude Code, Codex, and Pi (subagents, skills, MCP servers, plugin hooks, always-loaded rules, compaction), with the traps and the 2026-11 results.

- Refreshed staged third-party skills (anthropics e4bb5d9, claude-community 24479d5, danyuchn d714e53, herdrdev e8d7d97, humanlayer 4d69d20, khazix 76fc0f8, matt d653911, nicobailon 9d5f880, smarzban d5b1e7f) and regenerated the selection-preserving skills matrix.

- `update-agents.sh` has an "Antigravity CLI" step. `agy` updates itself in the background and has no update command, and its `install.sh` does nothing when `agy` exists. So the step runs `curl -fsSL https://antigravity.google/cli/install.sh | bash` only when `agy` is missing, and otherwise prints the version. On Windows it never runs `install.sh`: it warns with the PowerShell install command and fails the "agent CLIs" step, as for Claude Code.

- Windows SSH runs: `update-agents.sh` and `update-plugins.sh` add `~/.local/bin` to `PATH` when `claude.exe` is there and `claude` is not found (an SSH login shell in Git Bash has a minimal `PATH`). `update-agents.sh` never runs `claude.ai/install.sh` on Windows: it warns with the PowerShell install command and fails the "agent CLIs" step. Tests use a stub `uname`. agent-scripts#93.

- Handoff names: `global/rules/handoff.md` step 3 names the new tab and agent after the goal of the new session, not of the old one: label = a short goal (for example `fix-ps1-links`), name = the same text in lowercase with `-`, at most 32 characters. A coordinator keeps the prefix: label `[coord] <goal>`, name `coord-<goal>`. The `herdr-coordinator` skill says the same in the naming paragraph of step 5 and in the hand-over of step 8 (which said `<work>-coord<N>`).

- `global/rules/handoff.md` step 3 starts the new agent with the kind of the agent that hands off (`claude`, `codex`, or `pi`), not always `claude`. It also says that a new Codex tab can first show the folder-trust dialog or the "Hooks need review" screen, which Herdr can show as `idle`; read the screen and show it to the user. `AGENTS.codex.md` is unchanged (the build leaves out `handoff.md`). agent-scripts#94.

- Coordinator names: the `herdr-coordinator` skill and `global/rules/handoff.md` give a coordinator that another agent starts the tab label `[coord] <work>` and the agent name `coord-<work>`. Workers keep `<work>-<task>`.

- `global/rules/handoff.md` step 3 starts the new agent with no prompt and then sends the prompt with `herdr agent prompt`. A prompt in `agent start` kept the agent busy, so `agent start` timed out and did not keep the agent name. The `herdr-coordinator` skill now says that Claude Code, like Codex, shows a trust dialog on its first start in a folder.

- `handoff-windows-privacy-rewrite.md` step 7.5: bring the Codex context settings to the local `~/.codex/config.toml` (auto-compact 650000, `multi_agent_v2`, no global codegraph MCP), because a pull does not change that file. `nuc` had the old values and got them on 2026-11-23.

- `handoff-windows-privacy-rewrite.md`: removed the one-time section "Limited PC: continue here" (that run is done, agent-scripts#92). Its general rule moved to step 7.4: a PC with another memory system skips the `nowledge` lines, and the `!!! nowledge-mem` line is expected there.

- `handoff-windows-privacy-rewrite.md` step 7.4 adds the Codex `ponytail` marketplace and plugin, which the Mac has. On the limited PC, `update-plugins.sh` printed `!!! ponytail: Codex marketplace upgrade failed` without them. The limited PC section says that its `nowledge-mem` `!!!` line is expected.
- `handoff-windows-privacy-rewrite.md` step 3 compares the full ref name `refs/heads/main`. On the limited PC, `symbolic-ref --short HEAD` printed `heads/main` for `emacs.d`, and the old check skipped it. Step 4 tells how to replace a Windows home path in a restored line (pi resource paths start from `~/.pi/agent`). A new section lists the steps that are left on the limited PC.
- `handoff-windows-privacy-rewrite.md` step 7.4 now installs the Claude plugins and the Codex marketplaces and plugins that the Mac has (`~/.codex/config.toml` is local to each PC), then runs `update-plugins.sh`, which must print no `!!!` line. This is the same fix as on `nuc`.

- Rewrote `handoff-windows-privacy-rewrite.md` from the `nuc` run, for the next Windows PC: a link preflight with `check-agent-setup.sh` first, then Git Bash blocks in place of the untested PowerShell ones. Step 1 adds `git cherry`, the `forced-update` reflog check, and hits for each side branch and stash. Step 2 saves to patch files and file copies, not `git stash`. The reset skips a repo that is not on `main` and pulls `agent-scripts` first. Step 4 restores one file at a time with `git apply --3way` (an ignored file is copied back, a conflict is merged by hand, `jq` CRLF is stripped). The new step 7 runs `update-local.sh` and the full check. `handoff-windows-agent-setup-check.md` names the new guard step number.

- Added `global/bin/check-agent-setup.sh` and its fixture test: check Git link support, session link privilege, instruction pointers, and own skills, with `--preflight` before a pull. The Windows guide now uses the script and requires Developer Mode or an elevated shell.

- Added `handoff-windows-agent-setup-check.md`: steps for a Codex or Claude Code agent on a Windows PC to write and test `global/bin/check-agent-setup.sh` (Git link support, link privilege, the four pointers, the own skills), then deploy `global/` with it. It records that Developer Mode is off on `nuc`, so only an elevated session there can make links.

- Windows readiness for `global/`: `global/bin/install-skills.sh` falls back to a plain copy where `rsync` is missing (Git Bash), through the new `copy_dir_replace` in `agent-tooling/lib-copies.sh`, which `install_skill_copy` now calls too. `update-local.sh` and `update-all.sh` run `global/bin/install-skills.sh` as a last best-effort step, because the rules are links that a pull changes but the own skills are copies; a failure is one warning, shown with the cause, and it does not change the exit code of the run. `global/bin/setup-agent-instructions.ps1` now needs PowerShell 7.1 or newer (`#Requires -Version 7.1`) and makes relative links, the same targets as the Bash setup, computed from the physical link directory (Windows PowerShell 5.1 makes every target absolute, which puts the Windows user name into the link). Its test was stale (it expected `.claude\rules`, not `agent-rules`); it now checks the relative targets, links through folder links, and that 5.1 refuses; it passed in PowerShell 7.4.13 on `nuc` in a temporary folder. `install-skills.sh` keeps a destination that is a symlink or has an `.agent-scripts-copy` marker (the matrix distribution owns it) and warns once for each; a same-name folder without a marker is still replaced. The PowerShell setup stops before any change when a pointer has no relative target (another drive), and it resolves a link inside a link target. `global/bin/check-anvil-names` now checks `skills/anvil-advanced-ops/SKILL.md` (the old path did not exist, so the bare-name check never ran) and fails when a listed file is missing. `docs/windows.md` has a new section for a Windows PC without a `home` clone.

- Moved the global rules and the own skills from the private `home` repo to `global/` (ADR-0013): `AGENTS.md`, `AGENTS.codex.md`, `rules/`, `skills/` (`anvil-advanced-ops`, `architect`, `herdr-coordinator`), `bin/`, and `tests/`. A Windows PC no longer needs to clone `home`. This reverses the 2026-11-15 move. The files are a plain copy with no Git history. The scripts needed no path change, because each one finds its root from its own folder; only the `install-skills.sh` comment changed. `agent-tooling/verify.sh` runs `global/tests/` in a new section. The Mac pointers target `global/` now. ADR-0010 and ADR-0012 name the new paths, and ADR-0008's example sentence is updated. ADR-0013 gives the pull order for another machine: `agent-scripts`, the three settings repos, then `home`. The stale-artifact error, the missing-artifact hints, and the generated header now name `global/bin/build-codex-instructions.sh`, which also works from the repo root. The docs say that `AGENTS.codex.md` leaves out `rules/handoff.md`.

- `update-plugins.sh` stops `codex plugin list` after 60 s (one run hung for 9 minutes) and the inventory warning says `❌ timed out after 60s`. A timeout only skips the Codex plugin refresh, and the run still exits 0. Hosts without `timeout` run the command as before. `codex plugin marketplace upgrade` and `codex plugin add` have no limit.

- Refreshed staged third-party skills (anthropics e4bb5d9, claude-community 163301d, danyuchn 65c8ab6, herdrdev e8d7d97, humanlayer 4d69d20, khazix 76fc0f8, matt abeeaf9, nicobailon 9d5f880, smarzban d5b1e7f) and regenerated the selection-preserving skills matrix.

- Refreshed staged third-party skills (anthropics e4bb5d9, claude-community 163301d, danyuchn 65c8ab6, herdrdev e8d7d97, humanlayer 4d69d20, khazix 76fc0f8, matt abeeaf9, nicobailon 9d5f880, smarzban d5b1e7f) and regenerated the selection-preserving skills matrix.

- Adopted ADR-0012: Pi reads the tracked, inlined `AGENTS.codex.md` like Codex, because Pi 1.5.2 does not expand the `@` imports (about +3.2k input tokens per request). ADR-0010's status now marks its Pi pointer as superseded. The scripts and the artifact live in the `home` repo.
- `nowledge-lean-codex-pi.sh` prints `not found` when the Pi extension file, or the Codex plugin on an opted-in run, is not at its expected path, and `update-plugins.sh` shows that line as a warning. Before, a moved install path passed with the same "applied" line as a patched file. The script still exits 0 for this case, so the run never fails. A machine without Pi gets one warning line for each run.

- The Codex part of `nowledge-lean-codex-pi.sh` is opt-in: `update-plugins.sh` patches Pi only, and prints one line that says the Codex patch was skipped. To turn it on, run `NOWLEDGE_LEAN_CODEX=1 bash agent-tooling/nowledge-lean-codex-pi.sh` (or set the variable for `update-all.sh`), then approve the Nowledge hooks once in Codex. Before approval, Codex fails every hook of the plugin, including the Stop thread capture. The script also prints one result line for each CLI (`patched`, `already patched`, or `skipped`), `update-plugins.sh` shows these lines, and the Codex patch now needs `_write_hook_response` and `resume_context` to exist, so an upstream rename exits 1 and writes nothing. The test unsets `CODEX_HOME`.

- `nowledge-lean-codex-pi.sh` also patches `extensions/nowledge-mem.ts` of the installed `nowledge-mem-pi` package. The system prompt gets the search note instead of the Context Bundle and the guidance block, and the `nmem` reads that fill the bundle are skipped. `NMEM_FULL_CONTEXT=1` restores the full output. First-turn prompt tokens of `pi -p`: 11521 → 10813. The test covers the patch, a second run, and a missing anchor.

- Added `agent-tooling/nowledge-lean-codex-pi.sh`, and `update-plugins.sh` runs it after the plugin refresh. For Codex it patches `hooks/nmem-context.py` of the installed `nowledge-mem` plugin: session start injects one search note (same text as the Claude patch), a prompt injects nothing, and a thread resume still passes. `NMEM_FULL_CONTEXT=1` restores the full output. First-turn input tokens of `codex exec`, paired runs: 24714 → 23892. Codex hook trust covers the whole plugin: after the patch, Codex marks every hook of the plugin (start, prompt, and the Stop thread capture) as failed with "plugin contents changed; hook approval required" until the user approves the hooks again. Approve once after the first run. The test covers the patch, a second run, and a missing anchor.

- Stop the Codex copy of `eli5` (`skills-matrix.md` row `eli5` `skill`: Codex `Y` → `N`, counts updated), and `sync-skill-surfaces.sh` removed `~/.agents/skills/eli5`. `update-plugins.sh` also reapplies `eli5-lean.sh` after the plugin refresh; the test covers it.
- `update-plugins.sh` reapplies both lean patches from claude-code-settings (`nowledge-lean.sh` and `ponytail-lean.sh`) after the plugin refresh; the test covers both.
- Remove the `openai-codex` source (`openai/codex-plugin-cc`) from `sources.json` and its three report-only rows from `skills-matrix.md`, because the Claude Code plugin is uninstalled. `update-plugins.sh` no longer warns about its removed marketplace.

- `update-plugins.sh` runs `~/.claude/hooks/nowledge-lean.sh` after the plugin refresh, so `update-all.sh` and `update-local.sh` reapply the lean nowledge-mem patch before the next session. A failure is one warning. The test runs with a temporary `HOME`.

- Skills: deselected `tsk-cli` for Claude and Codex in the skills matrix, because `tsk` was removed from the Macs, and refreshed the derived counts. The staged source under `other-skills/smarzban/` stays.

- Refreshed staged third-party skills (anthropics e4bb5d9, claude-community 163301d, danyuchn 7073627, herdrdev ee5bfb5, humanlayer 4d69d20, khazix 725ac94, matt 5863806, nicobailon 9d5f880, smarzban d5b1e7f) and regenerated the selection-preserving skills matrix.

- Refreshed staged third-party skills (anthropics 1780c5e, claude-community 163301d, danyuchn 9c35169, herdrdev ee5bfb5, humanlayer 4d69d20, khazix 725ac94, matt 5863806, nicobailon 9d5f880, smarzban d1430bf) and regenerated the selection-preserving skills matrix.

- Corrected the README for `sync-upstream-overlay.sh --check`: it verifies that the recorded commit is in local Git history, not that `HEAD` contains it.

- Refreshed staged third-party skills (anthropics 1780c5e, claude-community 163301d, danyuchn 9c35169, herdrdev ee5bfb5, humanlayer 4d69d20, khazix 725ac94, matt 5863806, nicobailon 9d5f880, smarzban d1430bf) and regenerated the selection-preserving skills matrix.

- Added an `excluded` list to `agent-tooling/upstream-overlay.json`. `sync-upstream-overlay.sh` does not require or restore these paths, and keeps the list when it records a new upstream commit. `AGENTS.MD` is excluded because it moved to the `home` repo; this fixes the `verify.sh` failure that stopped `update-all.sh` from shipping. ADR-0008 has the amendment.

- Moved the global agent rules (`AGENTS.MD`, `rules/`, `AGENTS.codex.md`), the pointer setup and Codex build scripts, `check-anvil-names`, and the `anvil-advanced-ops` and `refresh-mac` skills to the `home` repo at `~/Projects/home`. This repo keeps only its own `CLAUDE.md`.

- Added `handoff-other-machines-privacy-rewrite.md` with Mac and Linux steps to save local work, move clones to the rewritten history, and enable the privacy guard.

- The tooling rules say the `enforce-modern-cli.sh` hook no longer blocks `ls`: a simple `ls` still maps to `eza`, and any other `ls` runs as typed. `grep` stays blocked. The heredoc warning no longer lists `ls`. Rebuilt Codex instructions.

- The Emacs config moved to the fork of `zHaOdANiuu/.emacs.d`, so the Anvil `org` note in the tooling rules and the `anvil-advanced-ops` skill now point at `~/.emacs.d/user-lisp/init-local-anvil.el` (`my/anvil-modules`, `my/anvil-optional-modules`). The tooling rules add two shell limits: `sd --` before a pattern that starts with `-`, and the `mv -i`/`rm -i` aliases that wait for an answer. Rebuilt Codex instructions and synced the skill copies.

- Added a `wellKnown` source type to `sources.json` and `update-skill-topology.sh`: a site that publishes `/.well-known/agent-skills/index.json` is fetched into staging with SHA-256 digest verification instead of cloned. `skill-md` entries also stage the `references/`, `scripts/`, and `assets/` files they name, and `archive` entries (`.tar.gz` or `.zip`) are unpacked with path, link, and size checks, so scripts a site adds later are staged (never run). Added the Metrix.Bar skill this way (`metrix-bar-skill`, staged under `other-skills/metrixbar/`) and selected it for Claude and Codex in the skills matrix.

- Added the Herdr skill from `herdrdev/herdr` as a staged source-only skill under `other-skills/herdrdev/` (`herdr-skill` in `sources.json`, upstream ee5bfb5) and selected it for Claude and Codex in the skills matrix.

- Refreshed staged third-party skills (anthropics 2c5958e, claude-community 163301d, danyuchn d48bfca, humanlayer 4d69d20, khazix cfa3436, matt 4ae2317, nicobailon 9d5f880, smarzban 5b30b8d) and regenerated the selection-preserving skills matrix.

- Refreshed staged third-party skills (anthropics 2c5958e, claude-community 163301d, danyuchn d48bfca, humanlayer 4d69d20, khazix cfa3436, matt 4ae2317, nicobailon 9d5f880, smarzban 5b30b8d) and regenerated the selection-preserving skills matrix.

- Global instructions add a rule: write a multi-line or long command for the user to a script file, and give one short command that runs it. Rebuilt Codex instructions.

- Global instructions add a Chinese prose rule: full-width punctuation, 「」 quotation marks, and no `/` as a conjunction. Rebuilt Codex instructions.

- Refreshed staged third-party skills (anthropics ca45fc4, claude-community 06ec7b6, danyuchn a610dbd, humanlayer 4d69d20, khazix 35bd05b, matt 4ae2317, nicobailon 3d592ad, smarzban 8d714a2) and regenerated the selection-preserving skills matrix.

- Removed claude-mem from all agents: dropped its `skills-matrix.md` plugin rows and source, and removed it from the `CLAUDE.md` dual-plugin example.

- `verify.sh` no longer prints a false "gitleaks not found" warning: `tests/check-privacy-test.sh` uses a clean gitleaks stub by default and a missing path only in its "no gitleaks" case.

- Refreshed staged third-party skills (anthropics ca45fc4, claude-community 06ec7b6, danyuchn 833810d, humanlayer 4d69d20, khazix 322346d, matt 4ae2317, nicobailon 2a34c38, smarzban 8d714a2) and regenerated the selection-preserving skills matrix.

- `refresh-mac` and `mac-maintenance` repo loops now run in bash: they drop zsh-only `print -r` and `${var:h}`/`${var:t}`, and `refresh-mac` labels a repo `pulled` only when HEAD moved, so up-to-date repos no longer show as pulled.

- `CLAUDE.md` adds a rule: shell snippets in scripts, skills, and docs use bash, with no zsh-only syntax unless the file has a `#!/bin/zsh` shebang.

- Refreshed staged third-party skills (anthropics ca45fc4, claude-community 06ec7b6, danyuchn 833810d, humanlayer 4d69d20, khazix 322346d, matt 4ae2317, nicobailon 2a34c38, smarzban 8d714a2) and regenerated the selection-preserving skills matrix.

- Refreshed staged third-party skills (anthropics ca45fc4, claude-community 06ec7b6, danyuchn 255631a, humanlayer 69d5fc6, khazix 322346d, matt 4ae2317, nicobailon 2a34c38, smarzban 8d714a2) and regenerated the selection-preserving skills matrix.

- Refreshed staged third-party skills (anthropics ca45fc4, claude-community 06ec7b6, danyuchn 8da6b63, humanlayer 653b641, khazix 322346d, matt a496f55, nicobailon 2a34c38, smarzban 8d714a2) and regenerated the selection-preserving skills matrix.

- Refreshed staged third-party skills (anthropics ca45fc4, claude-community 06ec7b6, danyuchn 8da6b63, humanlayer 653b641, khazix 322346d, matt a496f55, nicobailon 2a34c38, smarzban 8d714a2) and regenerated the selection-preserving skills matrix.

- Refreshed staged third-party skills (anthropics ca45fc4, claude-community 06ec7b6, danyuchn 8da6b63, humanlayer 653b641, khazix 322346d, matt a496f55, nicobailon 5f37886, smarzban 8d714a2) and regenerated the selection-preserving skills matrix.

- Refreshed staged third-party skills (anthropics ca45fc4, claude-community 06ec7b6, danyuchn 8da6b63, humanlayer 653b641, khazix 322346d, matt 59db609, nicobailon 5f37886, smarzban 8d714a2) and regenerated the selection-preserving skills matrix.

- Refreshed staged third-party skills (anthropics ca45fc4, claude-community 06ec7b6, danyuchn 8da6b63, humanlayer 653b641, khazix 322346d, matt 59db609, nicobailon 5f37886, smarzban 8d714a2) and regenerated the selection-preserving skills matrix.

- Add `handoff-windows-privacy-rewrite.md`: PowerShell steps to move a Windows clone to the rewritten history (save unpushed work before any fetch, reset, check all refs for hits), with the privacy guard kept off on that PC.

- Regenerated `package-lock.json` for the `puppeteer-core` `^25.9.0` range from the upstream sync, so `npm ci` in CI works again.

- Privacy guard (ADR-0011): `hooks/dispatch` runs `agent-tooling/check-privacy` in every repo through a global `core.hooksPath`, blocks added lines and commit messages with home paths, non-`noreply` emails, or `gitleaks` findings, then chains each repo's own `.git/hooks`. A reusable `gitleaks` workflow backs it up in CI. `rules/artifacts.md` points to it, and `rules/git.md` adds two `filter-repo`/`git grep` gotchas.

- Refreshed staged third-party skills (anthropics dbd4588, claude-community 06ec7b6, danyuchn 8da6b63, humanlayer 653b641, khazix 322346d, matt 5beb35b, nicobailon 5f37886, smarzban 8d714a2) and regenerated the selection-preserving skills matrix.

- Refreshed staged third-party skills (anthropics dbd4588, claude-community 06ec7b6, danyuchn cd62d29, humanlayer 653b641, khazix 322346d, matt 5beb35b, nicobailon 5f37886, smarzban 8e7c577) and regenerated the selection-preserving skills matrix.

- Rules: `secrets.md` says how to store a secret the user gives (copy, then pipe `pbpaste` into the command, then check the length with `wc -c`), and `tooling.md` adds a web-research route (`kagi_search_fetch`, `http-fetch`, then `kagi_extract` or `browser-fetch`).

- `refresh-mac` skill: the main Mac, which runs `update-all.sh` (ship) instead of `update-local.sh`, is now `macbook-pro-m1` (was `mac-mini-m1`).

- `anvil-advanced-ops` skill: add the `file-batch` operation field names (`replace` takes `old`/`new`, `replace-regexp` takes `pattern`/`replacement`), since a wrong name fails the whole batch with `wrong-type-argument stringp nil`, and note that U+00A0 can be lost in the JSON round trip. The description now also triggers on batching file edits.

- `refresh-mac` marks each result with ✅ (fine) or ❌ (failed) in the status table and count lines, and marks agent tooling ❌ when the update script's own summary shows a ✗ stage even with exit code 0.

- Add `agent-tooling/check-anvil-names`, run by `verify.sh`: it fails when `AGENTS.MD`, `rules/`, or the `anvil-advanced-ops` skill names an Anvil MCP tool that is not in the committed snapshot `agent-tooling/anvil-tools.txt`. It checks only `mcp__anvil*__` names, so a tool of another MCP server passes. A bare name in the skill must be a tool, so a real Elisp function such as `anvil-cron-list` does not pass. Refresh the snapshot with `--refresh` after an anvil bump or a module change.

- Tooling rules: the Anvil Git-read redirect now fires only for a command of Git reads alone (with `cd` and read-only filters), so Git reads inside a chain that does other work run.

- `anvil-advanced-ops` skill: fixed the tool-name prefixes (`mcp__anvil-emacs-eval__` for all tools, `mcp__anvil__` only for `emacs-eval*` and `nelisp-eval*`) and the cron tool IDs (`cron-list`, `cron-status`, `cron-run`, not `anvil-cron-*`).

- Tooling rules: when an agent sees a wasteful Anvil pattern (repeated full-file reads, repeated elisp, many calls for one edit), it changes to the correct tool immediately instead of at the end of the task.

- Tooling rules: keep each Git state read in its own Anvil call (a blocked read stops the whole Bash chain), quote zsh URLs that contain `?`, and use `sd` only for one-line patterns because a multi-line `sd -F` can match nothing and still exit 0.

- `refresh-mac` skips the Finder empty-Trash call when `~/.Trash` is already empty, because Finder errors with -128 then, and reports `skipped (already empty)`.

- Refreshed staged third-party skills (anthropics dbd4588, claude-community 06ec7b6, danyuchn 3944283, humanlayer 653b641, khazix 322346d, matt 49dd158, nicobailon 5f37886, smarzban 82e934e) and regenerated the selection-preserving skills matrix.

- Skills: added `smarzban/tsk` (`tsk-cli`) as a staged source-only skill under `other-skills/smarzban/`, enabled for Claude and Codex in the skills matrix.

- Refreshed staged third-party skills (anthropics dbd4588, claude-community 06ec7b6, danyuchn 3944283, humanlayer 653b641, khazix 322346d, matt 49dd158, nicobailon c820ac6) and regenerated the selection-preserving skills matrix.

- Rules: `tooling.md` drops the two zsh `noclobber` traps, because the dotfiles now turn `CLOBBER` back on. `AGENTS.codex.md` is rebuilt.

- Refreshed staged third-party skills (anthropics dbd4588, claude-community f60f045, danyuchn 32511c6, humanlayer 653b641, khazix 322346d, matt 49dd158, nicobailon 1b13136) and regenerated the selection-preserving skills matrix.

- Tooling: every `agent-tooling/` script that reads jq output now strips `\r`, because native `jq.exe` on Windows writes CRLF. Before this fix, `update-local.sh` under Git Bash asked Claude to update marketplace `ponytail\r` instead of `ponytail` and skipped installed plugins. `update-plugins-test.sh` covers this with a CRLF jq shim.

- Rules: `tooling.md` says the CLI hook does not check commands run over `ssh`, so a remote host that lacks `rg`, `fd`, `sd`, or `eza` uses `grep`, `find`, `sed`, and `ls`. The completion-review line in `AGENTS.MD` now applies only to tasks that edited files. `AGENTS.codex.md` is rebuilt.

- Rules: `tooling.md` drops the `$codex-first` routing rule and its "work directly" exception, says the CLI hook blocks `grep`/`ls` at the start of every command segment and that a blocked command does not run at all, and documents the `curl` GET/HEAD redirect to `http-fetch`/`http-head`. `AGENTS.codex.md` is rebuilt.

- Refreshed staged third-party skills (anthropics 683bc88, claude-community f60f045, danyuchn 32511c6, humanlayer ca7c808, khazix 322346d, matt 6fd9479, nicobailon 0cc6f15) and regenerated the selection-preserving skills matrix.

- Rules: `tooling.md` names the real `mcp__anvil-emacs-eval__` (Git, file, HTTP) and `mcp__anvil__` (eval) tool prefixes, says which commands the CLI hook blocks or rewrites, notes that Git global options do not get past the read-only Git hook and that `git diff --check` and `git diff -- <path>` stay allowed, names `trash` for deletes, and adds two zsh traps (`>>` under `noclobber`, empty `$EPOCHSECONDS`); regenerated `AGENTS.codex.md`. `refresh-mac` names `~/Projects/nix-config` for the Nix Darwin step and uses `rg`.

- Git: `.gitattributes` exempts staged `other-skills/` copies from whitespace checks, so upstream trailing whitespace no longer blocks the `update-all.sh` ship step.

- Refreshed staged third-party skills (anthropics 683bc88, claude-community f60f045, danyuchn 32511c6, humanlayer ca7c808, khazix 322346d, matt 6fd9479, nicobailon 0cc6f15) and regenerated the selection-preserving skills matrix.

- Rules: `tooling.md` names the Anvil tools that replace the read-only Git commands the redirect hook blocks, and notes that zsh `noclobber` needs `>|` to overwrite a file; regenerated `AGENTS.codex.md`.

- Refreshed staged third-party skills (anthropics 8a1541c, claude-community 87c843d, danyuchn 32511c6, humanlayer ca7c808, khazix 322346d, matt 24fe0ef, nicobailon 5846f5a) and regenerated the selection-preserving skills matrix.

- Skills: moved `refresh-mac` from staging into the repo-scoped `.agents/skills/`, with `.claude/skills` symlinked to it, so it loads only in this repo; dropped its matrix row.

- Refreshed staged third-party skills (anthropics 8a1541c, claude-community 87c843d, danyuchn 32511c6, humanlayer ca7c808, khazix 322346d, matt d81f3a1, nicobailon 5846f5a) and regenerated the selection-preserving skills matrix.

- Skills matrix: label a `skills/` mirror path that is repointed into staging with the staged source, not `steipete/agent-scripts`.

- Skills: disabled `agent-transcript`, `create-cli`, `internal-comms`, `markdown-converter`, `obsidian`, and `peekaboo` for both agents; Codex now uses Matt's released `handoff` (`skills/handoff` points into `other-skills/matt/`) and drops the in-progress `claude-handoff`.

- Refreshed staged third-party skills (anthropics 8a1541c, claude-community 87c843d, danyuchn 32511c6, humanlayer ca7c808, khazix 322346d, matt d81f3a1, nicobailon 5846f5a) and regenerated the selection-preserving skills matrix; dropped `resolving-merge-conflicts`, which upstream removed.

- Refreshed staged third-party skills (anthropics 3337550, claude-community a727be1, danyuchn 7d4a135, humanlayer ca7c808, khazix b81ad3b, matt c55ee46, nicobailon 7163c3e) and regenerated the selection-preserving skills matrix.

- Global rules: continue without asking unless blocked or before destructive actions, review the diff and mark unconfirmed claims before reporting, and check subagent evidence (from the Opus 5.5 prompting guide); regenerated `AGENTS.codex.md`.

- GitHub rule: thank `@login` only for other people's work, not for the repository owner's own changes; regenerated `AGENTS.codex.md`.

- Refreshed staged third-party skills (anthropics 34040c9, claude-community a727be1, danyuchn 7d4a135, humanlayer ca7c808, khazix 4f2db09, matt c55ee46, nicobailon 7163c3e) and regenerated the selection-preserving skills matrix.

- Refreshed staged-skill sync timestamps and regenerated skills-matrix token counts after the upstream ee4c719 sync.

- Synced upstream `steipete/agent-scripts` to ee4c719: added `peekaboo`, removed `one-password`, and refreshed mirrored skills; kept local `AGENTS.MD`, README, CI, and the retired `sync-skills` stub.

- Upload macOS release archives before publishing, preserve release/tag/commit state on failures, retry transient enclosure downloads, and retain changelog section spacing in release notes.
- Correct Octopool calling guidance for native JSON bundles, pagination, caller-owned headers, exact-run CI verification, and sandbox coverage.
- Guard Xcode installs with bounded Git/Python smoke checks and selected-bundle rollback; require a Git host preflight before Codex workers and document the stable-Xcode workaround.
- Fixed false missing-asset errors when verifying macOS releases with long asset lists.
- Route intentional Team restarts through one coordinator session on Stable, preserving explicit deployment approval and holding restarts while the coordinator is unidentified or unavailable.
- Require Peter's explicit approval for each Team server deployment and keep automatic deployment disabled, preserving scoped incident repair without an automatic follow-up upgrade.
- Correct the OpenClaw deployment account to `services@openclaw.org`.
- Corrected browser relay timeout recovery to persist canonical controls, distinguish per-step and total startup deadlines, require HTTP base URLs for explicit overrides, explain the 0.13.10 discovery fallback, and verify saved relay-only policy across daemon respawns.
- Pin macOS release credential runners to system Bash so the shared tmux server's PATH cannot select an incompatible shell.
- Fixed false macOS signing-canary failures on long signature reports while preserving Apple trust and Developer ID authority checks.
- Run the Codex direct-route preflight regression suite in CI with a clean environment and temporary HOME, covering private-home auth delivery and secret-safe failures without live credentials.
- Make Codex Keychain helper guidance independent of private reviewer HOME paths and add a secret-safe `--private-home` delivery diagnostic without changing reviewer isolation or provider selection.
- Align shared Codex routing rules with the canonical `codex-first` skill and its launch recipe instead of stale saved-defaults guidance; preserve the model gate and isolated review workflow.
- Added vm-lab bootstrap diagnostics for empty Apple-VZ clone disks and pre-output Bash heredoc stalls, with immutable-source safeguards and invocation-local shell fallback.
- Simplified requested agent transcripts and require scope trimming before previews or publication; helpers that rerender sessions cannot reuse approval of edited Markdown.
- Set `codex-first` workers and Codex-backed reviews to GPT-6 Astra with high reasoning and Fast service, including fresh, resumed, and watchdog launches.
- Removed the retired private launch-skill dependency from shared instructions and Claude routing; Codex workers now inherit saved model, reasoning, and service-tier defaults.
- Scoped release-time-only changelog generation to `openclaw/openclaw`; restored changelog updates at landing and post-release `Unreleased` sections for every other repository.
- Fixed Bash 3.2 escaping of captured macOS release direct-reference values in the private environment handoff.
- Prevented macOS release credential diagnostics from replaying provider stderr or secret-bearing JSON/parser errors; added synthetic regression coverage.
- Fixed skill sync nesting links inside locally owned directories; added bounded allowlisted self-link repair and read-only audit detection.
- Removed the machine-specific 1Password skill from the public skill set; local discovery now uses its private owner.
- Fixed `clawsweeper-status` aborting before activity sections on large workflow snapshots while preserving row caps and upstream errors.
- Fixed `clawsweeper-status` public queue parsing, preserved optional health fields without shifted columns, and added a separate publication-tail summary.

- Refreshed staged third-party skills (anthropics 34040c9, claude-community a727be1, danyuchn 7d4a135, humanlayer ca7c808, khazix 4f2db09, matt c55ee46, nicobailon 7163c3e) and regenerated the selection-preserving skills matrix.

- `refresh-mac` now ends by updating agent tooling: `update-all.sh` (which ships) on `mac-mini-m1`, `update-local.sh` on other Macs.

- Refreshed staged-skill provenance metadata and regenerated the selection-preserving skills matrix.

- Refreshed staged third-party skills (anthropics 34040c9, claude-community a727be1, danyuchn 7d4a135, humanlayer ca7c808, khazix 4f2db09, matt c55ee46, nicobailon 7163c3e) and regenerated the selection-preserving skills matrix.

- Sped up skill-surface distribute on Git Bash by hashing copies in one Python process instead of per-file `sha256sum` spawns.

- Added `agent-tooling/setup-agent-instructions.ps1`, the Windows PowerShell counterpart of the instruction-pointer setup: absolute native symlinks, global `core.symlinks true`, Git-for-Windows placeholder replacement, and `-Force` to replace a leftover regular file at a pointer path.

- Refreshed staged third-party skills (anthropics 34040c9, claude-community a727be1, danyuchn 7d4a135, humanlayer 3c26291, khazix 48e8ba5, matt 3cca18b, nicobailon 7163c3e) and regenerated the selection-preserving skills matrix.

- Simplified global instructions with ASD-STE100 wording and topic links. Moved secrets and artifact rules into separate files. Kept strict privacy, allowed non-overlapping work in dirty trees, and allowed worktrees outside repositories without asking. Rebuilt Codex instructions.

- Dropped the `AGENTS.MD` identity line, the `make a note` rule, the outward-send guard, the delete-old-path compatibility contract, and the Claude-for-Chrome env marker; push authority, secrets, and the personal-identifier rules stay, and `AGENTS.codex.md` is rebuilt to match.

- Refreshed staged third-party skills (anthropics 41bbe19, claude-community a727be1, danyuchn 7d4a135, humanlayer 3c26291, khazix 3fa8741, matt 3cca18b, nicobailon 7163c3e) and regenerated the selection-preserving skills matrix.

- Registered `eli5` (anthropics/claude-plugins-community) in `sources.json` as a `plugin-claude-only` source: installed natively as a Claude plugin (`eli5@claude-community`), and staged for Codex via `other-skills/claude-community/` with the skill row selected (`N`/`Y`) in the skills matrix. The rest of the repo's local plugins (`quickdesign`, `testdino-*`, `tres-*`) are staged but left unselected.

- `refresh-mac` now records each repo's dirty status before pulling and reports a per-repo table (repo / dirty / result) plus a `dirty: N` count, instead of a single terse pulled/skipped/failed line.

- Refreshed staged third-party skills (anthropics 41bbe19, danyuchn 6f7bb36, humanlayer 3c26291, khazix 7a5c493, matt 3cca18b, nicobailon 7163c3e) and regenerated the selection-preserving skills matrix.

- `refresh-mac` now attempts `git pull --ff-only` on every repo under `~/Projects` instead of pre-filtering dirty ones by `git status`; `--ff-only` already refuses safely on a conflicting local change, so a dirty repo whose changes don't touch the incoming diff pulls instead of being skipped. Also dropped a stray personal name from the skill text.

- Refreshed staged third-party skills (anthropics 41bbe19, danyuchn 6f7bb36, humanlayer 3c26291, khazix 7a5c493, matt 3cca18b, nicobailon 7163c3e) and regenerated the selection-preserving skills matrix.

- Refreshed staged third-party skills (anthropics 41bbe19, danyuchn 6f7bb36, humanlayer 3c26291, khazix 7a5c493, matt 3cca18b, nicobailon 7163c3e) and regenerated the selection-preserving skills matrix.

- Fixed `sync-upstream-overlay.sh`'s `--check` to stop requiring the recorded upstream commit to be a merge-ancestor of `HEAD`. This repo lands changes via squash, which discards that ancestor relationship even after a real sync, so `verify.sh` failed on every run regardless of overlay state; path completeness, which the check already verifies, is the actual invariant the overlay guarantees.

- Refreshed staged third-party skills (`danyuchn/asd-ste100-skill` e4d64d1, `nicobailon/visual-explainer` 7163c3e) and regenerated the selection-preserving skills matrix.

- Registered `danyuchn/asd-ste100-skill` in `sources.json` as a `source-only` staging source and selected it (`Y`/`Y`) in the skills matrix, so the ASD-STE100 plain-language-rewrite skill installs on both Claude and Codex. The repo keeps `SKILL.md` at its root rather than under a per-skill subdirectory, so the source id doubles as the discovered skill name.

- Fixed `install_stage_tree`/`copy_contents_match` in `agent-tooling/lib-staging.sh` to exclude `.git` when staging a source whose skill directory is the clone root itself; previously the nested `.git` got copied into tracked `other-skills/` staging and made `--check` report false content-mismatch drift.

- `AGENTS.MD` gates its conditional rules with `<important if>` blocks, so the harness note that global context "may or may not be relevant" no longer flattens the whole file: the identity line, the topic rules table, and Communication stay unconditional, while secrets, push authority and destructive ops, external sends, personal identifiers and machine-specific paths, compatibility, and the note rule each carry their own trigger. The topic rules table moves to the top because it decides which file to open next, the "everything below applies to every task" line is dropped as no longer true, and the CodeGraph and `claude-env` marker blocks stay verbatim since external tooling regenerates them.

- English coaching ran only when a task happened to route to `rules/english.md`, so it was easy to skip; the Communication section now inlines an always-on trigger to check every reply against it, and the redundant Topic rules link is dropped.

- Fixed stale Anvil MCP tool names in `rules/tooling.md`: file-edit tools now use the actual `mcp__anvil-emacs-eval__*` names, and heavy elisp ops route through `mcp__anvil__emacs-eval-async` instead of `anvil-worker-call`, which is an Elisp function, not an MCP tool.

- Refreshed staged third-party skills (anthropics 3b3fad9, humanlayer 3c26291, khazix 7a5c493, matt 6654f6b, nicobailon df35d97) and regenerated the selection-preserving skills matrix.

- Refreshed staged third-party skills (anthropics 3b3fad9, humanlayer 3c26291, khazix 7a5c493, matt 6654f6b, nicobailon df35d97); `handoff` now sources from mattpocock/skills instead of steipete/agent-scripts.

- Broadened the `humanlayer-skills` source's subroot from `plugins/improve-claude-md/skills` to `plugins`, so staging mirrors the repo's whole plugin tree instead of one plugin; picked up `build-iterated-agentic-loop`, `design-control-loop`, and `narrow-react-prop-types` alongside `improve-claude-md`, and selected `show-me` (`Y`/`Y`) so it installs on both Claude and Codex.

- Refreshed staged third-party skills (anthropics 3b3fad9, khazix 7a5c493, matt 6654f6b picking up `retro`, nicobailon df35d97).

- Instruction pointers are relative symlinks, computed from each pointer's physically resolved directory since `~/.claude`, `~/.codex`, and `~/.pi` are themselves symlinks into other checkouts; an existing pointer that resolves correctly but is spelled absolutely is normalized in place, and the absolute form remains the fallback where `realpath --relative-to` is unavailable.

- Setup points Pi at `AGENTS.MD` through `~/.pi/agent/AGENTS.md`. Pi 0.84.2 resolves and opens the `~/.claude/rules` links, verified against a live run, so it gets the split root rather than the inlined Codex build; `agent/*` is already ignored in `pi-settings`, so the pointer needs no change there.

- Adopted ADR-0010: Codex reads a tracked, inlined instruction artifact because it has no import syntax, extending ADR-0002's explicit-invocation rule for instruction pointers with one installer-owned predecessor migration; `CONTEXT.md` gains the instruction pointer vocabulary.

- Setup no longer creates `~/.claude/AGENTS.md`. It duplicated `~/.claude/CLAUDE.md`, which is the file Claude Code actually reads, and nothing recorded a reason for it; the fleet audit and schema drop it too, and the Codex pointer there now expects the generated `AGENTS.codex.md` rather than `AGENTS.MD`.

- Global rules now forbid automatic shipping, personal identifiers, and machine-specific paths: push needs a per-task ask with no repository exempt, finishing a task authorizes nothing, published history is never rewritten unasked, and no tracked or generated file may carry a local account name or an absolute path.

- `AGENTS.MD` links its topic rules as `~/.claude/rules/<name>.md`. The repo-relative form resolved against the agent's cwd, so the links were dead in every project that has no `rules/` directory of its own; the test suite now rejects a non-home-relative link and checks that the links resolve from a cwd outside this checkout. Setup links `~/.claude/rules` as one directory symlink rather than per file, and treats a pointer that already resolves to the right target as correct, so a relative symlink is no longer reported as foreign on every run. Setup also migrates the installer-owned predecessor of `~/.codex/AGENTS.md`, a symlink to `AGENTS.MD`, which it previously mistook for user state and which since the split leaves Codex with only a link list it cannot follow. A regular file at that path is never touched, only reported: nothing distinguishes the short-lived generated one from a file the operator wrote.

- Codex reads tracked `AGENTS.codex.md` (`AGENTS.MD` plus every `rules/` file inlined), built by `agent-tooling/build-codex-instructions.sh` and reached by symlink, since Codex has no import syntax and will not open a file it is only linked to. Tracking the artifact means `git pull` refreshes it, so no install lifecycle can go stale; `--check` and the test suite fail on drift. `setup-agent-instructions.sh` preserves foreign symlinks on every pointer including dangling ones, links `rules/` per file into `~/.claude/rules/` so unrelated user rules there survive, and `AGENTS.MD` links `rules/` relatively. The Waza English-coaching block moved into `rules/english.md`.

- Split the global `AGENTS.MD` for progressive disclosure: root keeps hard rules only (communication, secrets, push authority, destructive ops, external sends, compatibility) and links to new `rules/git.md`, `rules/github.md`, and `rules/tooling.md`; resolved the "no separate CLAUDE.md" note rule, the CodeGraph/Anvil/rg search precedence, and the `gh pr view` vs `--json` conflicts.

- Registered `nowledge-mem` (nowledge-co/community) in `sources.json` as a dual-plugin source so `update-plugins.sh` refreshes both native marketplaces; `update-agents.sh` now also runs an explicit `pi update --extension npm:nowledge-mem-pi`, since `pi update --extensions` only refreshes git-sourced packages and silently skips npm ones.

- Refreshed staged third-party skills (anthropics 3b3fad9, humanlayer 3c26291, khazix 7a5c493, matt 5b15a47, nicobailon df35d97) and regenerated the selection-preserving skills matrix.

- Refreshed staged third-party skills (anthropics 3b3fad9, humanlayer 3c26291, khazix 7a5c493, matt 5b15a47, nicobailon df35d97) and regenerated the selection-preserving skills matrix.

- Removed claude-mem from `sources.json`: the dual-plugin source entry, `agent-tooling/repair-claude-mem-marker.sh` and its test, and the ADR-0007/README/CONTEXT.md references to the marker-repair exception are gone; Claude Code and Codex claude-mem installs are managed separately from this repo.

- Refreshed staged third-party skills (anthropics 0a64e39, humanlayer 3c26291, khazix 7a5c493, matt 9c9f36c, nicobailon ff8cd15) and regenerated the selection-preserving skills matrix.

- Cut 794 lines of dead and speculative code from `agent-tooling/`: removed the four `lib-copies.sh` helpers no updater calls (`sync_skill_copies`, `cleanup_marked_skill_copies`, `regen_gitignore_block`, `check_skill_copy_updates`), the maintainer-orchestrator prose-freeze policy and its test, and the `gh secret set --body -` linter; `repair-claude-mem-marker.sh` now reads versions with `jq` instead of two embedded Node programs and `sync-skill-surfaces.sh` no longer re-execs through Ruby, so neither path needs an interpreter beyond Bash.

- Refreshed staged third-party skills (anthropics f379e5a, humanlayer 3c26291, khazix 7a5c493, matt 9c9f36c, nicobailon ff8cd15) and regenerated the selection-preserving skills matrix.

- Tightened the `anvil-advanced-ops` pointer and body against the writing-for-agents levers: the description now carries one trigger per branch and covers the previously untriggered org-mode and HTTP sections, the stale `anvil-optional-modules` copy and the self-cancelling cron note are gone, and the forbidden worker tool names no longer sit in context.

- Restored the `anvil-advanced-ops` compression and Layer-2 disclosure sections after enabling Anvil's `state`, `shell-filter`, `context`, and `disclosure` optional modules, which register all nine previously missing tools; the skill now records the required module list so a missing tool points at the config rather than looking like a bug.

- Rewrote the `anvil-advanced-ops` skill against the tools Anvil actually registers here: dropped the `anvil-org-*` and `shell-run`/`context-compress` sections whose tools do not exist, pointed heavy Emacs work at `emacs-eval-async` polling instead of `anvil-worker-call` (an Elisp function, not an MCP tool), and replaced the dead compression advice with file-disclosure layers and server-side HTTP extraction.

- Installed the `ponytail` plugin (DietrichGebert/ponytail 4.9.0) on Claude Code, Codex, and Pi, and registered it in `sources.json` as a dual-plugin source so `update-plugins.sh` refreshes both native marketplaces; Pi is already covered by `pi update --extensions`.

- `tests/repair-codex-registry-test.sh` runs the repair script from a fixture copy with its own `sources.json`, so adding a Codex plugin source no longer fails the test for a healthy registry.

- `agent-tooling/update-agents.sh` no longer installs or updates the Grok CLI; the x.ai installer step is removed.

- Added `agent-tooling/repair-claude-mem-marker.sh`: an explicit, marker-only Codex claude-mem repair that defaults to restoring missing or stale runtime markers from each installed package version; ADR-0007 records this narrow cache-write exception.

- Refreshed staged third-party skills (anthropics f6656c1, humanlayer 3c26291, khazix 299e201, matt 068b6e0, nicobailon ff8cd15) and regenerated the selection-preserving skills matrix.

- Refreshed staged third-party skills (anthropics f6656c1, humanlayer 3c26291, khazix 299e201, matt 068b6e0, nicobailon ff8cd15) and regenerated the selection-preserving skills matrix.

- Refreshed staged third-party skills (anthropics f6656c1, humanlayer 3c26291, khazix 299e201, matt 068b6e0, nicobailon ff8cd15) and regenerated the selection-preserving skills matrix.

- Adopted ADR-0009: tooling manages tracked skill content only, native plugins become user-managed per-machine state with a best-effort refresh helper, and the topology engine's replacement by a staging-only acquire is decided; glossary updated accordingly.

- Replaced the topology engine and its private-adapter protocol with a staging-only `update-skill-topology.sh` (~3,550 lines deleted) whose check mode distinguishes install, update, and remove, and merged `skill-topology.json` and `registry.json` into one `agent-tooling/sources.json`; a routine acquire now reconciles in about ten seconds instead of twenty-two minutes.

- Added `agent-tooling/update-plugins.sh`: best-effort native plugin refresh on every machine that skips permanently failing marketplaces (ADR-0007), reports an unreadable plugin inventory instead of silently skipping every update, and never fails the run.

- One command per machine: `update-all.sh` now ships by default (`--no-ship` for a review run) and `update-local.sh` fast-forward pulls before updating, so secondary machines — including Windows under Git Bash — need a single command. Retired `scripts/sync-skills` to a refusing stub.

- Added `agent-tooling/repair-codex-registry.sh`: report the Codex marketplaces and plugins this repo expects, and re-register with `--fix` the ones Codex has lost. Operator-run through `codex` commands only, never wired into the updaters (ADR-0007).

- Cached plugin-source clones under `~/.cache/agent-scripts/source-clones/`, so acquire refreshes one shallow clone per source instead of cloning every marketplace repository again on each run; check mode stays hermetic.

- `agent-tooling/update-agents.sh` now runs `pi update --extensions` after `pi update`, so installed Pi packages stay current with the CLI.

- Added an upstream-complete root overlay: preserve every recorded `steipete/agent-scripts:main` path while keeping local additions and modifications, with a clean-worktree sync command and offline verification.

- Added headless Sparkle signing through scoped 1Password references, with public-key validation, mode-0600 temporary files, and cleanup on success or failure.

- Added explicit Ship mode to `update-all.sh`: require a clean worktree, pull first, run and validate the update, record the changelog, commit, push, pull with fast-forward only, and verify the final state.

- Refreshed staged Anthropic, HumanLayer, Khazix, Matt Pocock, and visual-explainer skills, generalized the `refresh-mac` trigger, and regenerated the selection-preserving skills matrix.

- Updated `agent-tooling/update-agents.sh` to install Pi with its native installer when missing and run `pi update` when present.

- Added `refresh-mac` for Claude and Codex: keep project pulls and Trash cleanup, apply the Nix Darwin configuration, and leave Nix-managed Homebrew unchanged.

- Reconciled `steipete/agent-scripts` through `067178d`: refreshed shared skills, added `codexbar`, `telecrawl`, and `project-structure`, updated fleet and release checks, corrected GitHub secret stdin guidance, and removed the obsolete scoped commit helper.

- Stopped acquire retrying a Codex marketplace refresh that can never succeed: `codex plugin marketplace upgrade` re-clones the whole upstream repo under a hardcoded 30s timeout, so `thedotmack/claude-mem` (~330MB, ~44s) fails identically on all three attempts and reported the same error three times. The adapter now recognises the clone-timeout signature, stops after the first attempt, and names ADR-0007 and the manual repair; failures that could be transient keep the full retry budget.

- Fixed `agent-tooling/update-local.sh` never updating native plugins, which froze them at whatever version a secondary machine first installed (observed: `mattpocock-skills` stuck at 1.2.0 against upstream 1.2.3, plus claude-mem and Waza). Plugin reconciliation lived only in the acquire phase, which `update-local.sh` skips because acquire also mirrors tracked staging — but plugins are per-machine CLI state that git never carries, so distribute reported success while the plugins stayed stale. Acquire gains `--plugins-only`, which narrows every source loop to registry entries owning a native plugin and writes no staging, and `update-local.sh` now runs it between the CLI and distribute steps.

- Fixed `sync-skill-surfaces.sh` permanently erroring on a selected skill whose surface copy predates the marker era: the planner rejected every unmarked directory outright, even though `install_skill_copy` would have adopted it, so a pre-marker copy could never gain a marker and the run failed on each pass. Both layers now share one `copy_is_adoptable` predicate, and a directory with planned drift is no longer also reported as preserved.

- Refreshed staged third-party skills and author index, adding Matt Pocock's `wait-what` and `writing-for-agents` while retiring eight Codex selections removed upstream.

- Fixed `agent-tooling/update-agents.sh` leaving Codex permanently unusable after an interrupted install: npm retires the Codex launcher before fetching the ~126MB platform tarball and only restores it on success, so a killed run dropped `codex` off `PATH` and every later run re-downloaded the whole tarball instead of recovering. The Codex step now restores a present-but-unlinked package on Unix and Windows Git Bash (falling through to a real reinstall if the tree is truncated), which also lets the existing up-to-date check skip the download.

- `agent-tooling/update-agents.sh` now installs Claude Code (native installer) and Codex (`npm install -g @openai/codex`) when the binary is missing from `PATH`, instead of only updating an existing install; verifies the binary is runnable after install before reporting success.

- Added `agent-tooling/update-local.sh`: agent CLI updates + offline distribute only, for secondary machines that pull already-committed staging changes instead of running the network acquire phase; the topology cutover policy now recognizes and requires the public command.

- Ported the selection-preserving skills-matrix generator from Python to Bash/awk without changing its generated report, including Unicode character-based token estimates (#51).

- Collapsed acquire manifest and registry schema validation from 360 per-field `jq` launches to two single-pass invocations, removing the Windows Git Bash startup bottleneck while preserving diagnostics (#50).

- Replaced manifest-generated distribution overrides with direct, offline matrix reconciliation and selection-preserving matrix generation (#49).

- Kept skills-matrix output UTF-8 on Windows and preserved canonical npx source attribution after deliberate legacy lock removal.

- Stopped stale report-only plugin rows from blocking skill-surface reconciliation after their local plugin caches are removed; live plugin destination edits still require a decision.

- Migrated legacy Claude skills-root pointer files into collision-safe backups before creating the managed per-skill surface, fixing Windows distribution failures.

- Dropped the staged `skill-creator` Codex copy (matrix row now `N|N`); Claude keeps it through the native `claude-plugins-official` plugin.

- Fixed `generate-skills-matrix.py` folding the staged `anthropics/skills` `skill-creator` copy into the `claude-plugins-official` plugin row once that plugin was installed locally: the registry's explicit `matrixSource` now wins over the plugin-name-collision fallback, which had blocked distribute with a spurious plugin-row-edit decision.

- Made `agent-tooling/update-skill-topology.sh` acquire-only (complete tracked staging + native plugins), changed `update-all.sh` to agent updates → acquire → offline distribute, and hardened verification against resurrected single-pass entry points (#47).

- Added offline distribute command `agent-tooling/sync-skill-surfaces.sh`: matrix validation/overrides/report, surface copies from tracked staging, orphan cleanup, Codex hygiene, and Claude root migration without network; missing selected staging content fails naming acquire/`git pull` (#46).

- visual-explainer Codex delivery stages under `other-skills/nicobailon/` with `.source.json`; surface marker points at staging; Claude stays native-plugin (#45).

- Deleted legacy npx skills-lock removal mutation; known npx lock entries now report `legacy-npx-lock-entry` decision-required with the lock left byte-identical (#44).

- Tracked foreign skill staging: `other-skills/<owner>/` is fully tracked with no staging gitignore blocks or per-skill `.agent-scripts-copy` markers; each source dir gets a refreshed `.source.json` (upstream repo, commit, sync time), and surface copies keep three-line markers pointing at the tracked staging path.

- Reserved GPT-5.6's maximum output budget in `codex-huge-context` and moved fleet compaction to a verified 922K input window with an 820K safety threshold.
- Made `codex-first` treat the Gorilla-backed Clawdex endpoint as already model-routed, preventing recursive Codex delegation after the fleet proxy migration.
- Added a secret-safe Codex direct-API preflight so million-token launches fail before an unauthenticated Responses request when a machine is missing its Keychain delivery copy.

- Rules: `tooling.md` adds two shell limits: in zsh, store a command in a function (a variable does not split into words), and write a remote script that uses `grep`, `ls`, or `find` to a file, then run `ssh host sh -s < file`, because the hook reads those words inside a heredoc as commands.

## 2026-07-25 — Mattpocock/Humanlayer Governance Migration
- Generalized `npx-source.sh` to support multiple npx-only sources instead of hardcoding mattpocock/skills, and registered `humanlayer/skills`.
- Migrated 39 mattpocock skills from raw, stale npx installs to governed staged copies on codex.
- Staged humanlayer/skills' `improve-claude-md` but left it off codex — the installed copy diverged from upstream and the safety gate correctly declined to auto-adopt it.
- Reverted a bad `visual-explainer` dual-plugin reclassification that broke its custom adapter; removed `claude-code-setup`, `frontend-design`, and `superpowers` from codex as unmanageable via this tool's plugin adapters (shared multi-plugin marketplace repo, no per-plugin Codex manifest).
- Dropped the stale `remember` matrix row (confirmed uninstalled upstream) and refreshed khazix's `aihot` staged copy to current upstream.

## 2026-07-24 — Agent Tooling Folder
- Moved the skill/topology update machinery (`update-skill-topology.sh`, `update-all.sh`, `update-agents.sh`, `verify.sh`, `validate-skills`, `lib-copies.sh`, `generate-skill-index.sh`, `generate-skills-matrix.py`, the `test-*-policy` gates, `distribution-topology/`) plus `skill-authors.json`, `skill-topology.json`, and `skills-matrix.md` out of `scripts/`/`docs/`/repo root into a new `agent-tooling/` folder, leaving unrelated personal utilities (`committer`, `nanobanana`, `shazam-song`, `browser-tools.ts`, `docs-list.ts`, `trash.ts`) and the external `skills.sh.json` marketplace manifest where they were.

## 2026-07-24 — Khazix Staging Rename
- Fixed `khazix-skills` staging under `other-skills/khazix/` instead of the colliding `other-skills/marcus/` name (that bucket belongs to the unrelated `marcus`-authored repo-owned skills), and de-fragilized two tests that had asserted a specific live skill-selection value instead of manifest structure.

## 2026-07-24 — Live-Host Matrix Reconciliation
- Bootstrapped the real `~/.claude/skills` managed root, missing on this host since #38 landed, and reconciled it clean, closing #37.
- Trimmed the Claude/Codex skill selection to a curated subset via `docs/skills-matrix.md` hand-edits, applying the removals through the reconciler and regenerating the manifest override block.

## 2026-07-23 — Node Verification Toolchain
- Replaced the repo development Bun toolchain with Node.js 22.18+ and npm, migrating browser-helper tests and smoke verification while retaining claude-mem's external Bun runtime checks.

## 2026-07-23 — Foreign Skill Staging
- Moved source-only and npx-only inventories out of agent surfaces into owner-grouped `other-skills/{marcus,anthropics,matt}/`, tracking Marcus content while ignoring reproducible Anthropic and Matt copies (#34).
- Installed only manifest-selected staged skills per agent, using Claude plugins for plugin-classified sources and staged copies for Codex (#35).
- Split the generated skills matrix into manifest-derived Claude/Codex selections and attributed the tracked mirror to `steipete/agent-scripts` (#36).
- Replaced the repo-wide Claude skills symlink with a fail-closed managed directory of marker-verified per-skill copies (#38).
- Made `Type: skill` matrix rows the fail-closed selection input for repo-owned and foreign copies, generating marked per-source manifest overrides while rejecting inventory mismatches and plugin-row edits (#39).
- Folded skills-matrix report regeneration into successful topology reconciliation while keeping `--check` byte-preserving (#40).
- Recorded matrix type-keyed selection policy and corrected Claude-surface setup, routing, and glossary documentation (#41).

## 2026-07-23 — Upstream Skills Mirror
- Replaced tracked `skills/` with the exact 53-skill `steipete/agent-scripts:main` tree, refreshed author attribution, and retired the duplicate Codex-authored `maintainer-orchestrator` copy (#33).
- Made tracked mirror identities win copy-source overlaps and documented recovery of the pre-mirror tree plus reproducible ignored copies.

## 2026-07-21 — Dual-Plugin Skill Model
- Replaced the source-wide `plugin-both` classification with per-skill `dual-plugin` terminology in the glossary, topology manifest, adapter registry, and reporting fixtures.
- Required plugin bundle metadata to declare expected skill identities (`plugin.skills`) for later runtime verification; dual-native Claude/Codex reconciliation stays on the existing private adapter path.
- Verified dual-plugin bundles through native marketplace state, installed plugin paths, and every declared runtime skill on both Claude Code and Codex; missing runtime components now block verification without fallback delivery.
- Gated dual-plugin copy migration on both native runtimes, reporting retained/eventual removals in check mode and deleting only verified skill identities across managed, tracked, untracked, or edited copies without fallback delivery.
- Added phase-specific migration events, no-fallback recovery guidance, clean/idempotent repeat state, and post-migration regression proof that missing plugin skills never recreate copies.

## 2026-07-21 — Skill Author Index
- Added an explicit per-skill author registry (`skill-authors.json`, all 83 skills) and `scripts/generate-skill-index.sh`, which generates `INDEX.md` grouping every distributed skill by true upstream author; `skills/` stays flat (ADR-0003, #26). `--check` gates freshness and fails on any unattributed on-disk skill.
- Removed the remaining untracked onecli staging artifacts and their author-registry entries.
- Prevented Claude plugin command output from contaminating visual-explainer reconciliation records while preserving actionable mutation failures, aligned topology tests with Codex-only Anthropic overrides, and preserved explicitly disabled plugin state during freshness checks and updates.

## 2026-07-21 — Matt Skills Plugin Migration
- Split the Matt skills source into a Codex-only npx source and a Claude-only `mattpocock-skills` plugin source, moving Claude delivery from gitignored copies to the plugin marketplace while leaving Codex npx delivery unchanged.
- Added a marketplace-manifest version fallback that resolves the plugin's own `plugin.json` when the marketplace entry omits a version, and updated the topology real-manifest guard for the split.

## 2026-07-15 — Skill Retirement
- Removed the repo-owned `onecli-gateway` skill from Claude and Codex distribution.

## 2026-07-14 — Skill Topology Final Cutover
- Added the OpenAI Codex plugin as a manifest-managed Claude-only source.
- Prevented successful source-refresh output such as `Already up to date.` from contaminating the adapter inventory protocol and failing Anthropic, neat-freak, or visual-explainer reconciliation.
- Replaced the maintainer-orchestrator policy verifier with Bash, preserving its policy and diagnostic contract while removing its Ruby prerequisite and adding no-Ruby success and failure coverage.
- Replaced the private Node topology core with one Bash implementation, preserving public command behavior while adding no-Node command and topology-suite regression coverage.
- Reduced routine updates to agent CLIs then manifest-owned topology reconciliation, preserving ordered run-all execution, concise summary output, and aggregate failure behavior.
- Removed all legacy per-source updater commands and generic plugin policy code without shims; added a verifier gate that enforces the private adapter handshake and rejects restoration of bulk repo publication.
- Completed human topology reporting with live phase progress, one explicit source/destination/change/result table for every outcome, TTY-only color with `NO_COLOR`, and undecorated single-document JSON output.

## 2026-07-14 — Codex Root Hygiene and Instruction Setup
- Moved legacy `~/.codex/skills` migration and final verification into `update-skill-topology.sh` as an independent responsibility, with non-mutating checks, collision-safe timestamped backups, partial-failure reporting, safe reruns, and separate black-box coverage.
- Deleted the conflicting `sync-skills` mirror without a compatibility shim and added explicit idempotent `setup-agent-instructions.sh`, which owns only absent/shared instruction pointers and preserves real files and foreign symlinks.

## 2026-07-14 — Matt Skills Topology
- Added a manifest-scoped Matt skills adapter with both-surface defaults, a Codex-only `code-review` override, complete upstream/lock preflight, precise renamed/removed cleanup, partial-failure detection, and final verification.
- Retired generic global npx updates and `find-skills` bootstrap/distribution; unknown skills-lock sources now require a decision before mutation, while reconciliation removes only the known `find-skills` lock entry and owned copies.

## 2026-07-14 — Plugin-Distributed Skill Topology
- Added non-mutating native-plugin freshness checks against temporary remote marketplace clones, with planned-install/update reporting, fail-closed discovery, byte-preservation coverage, and reconcile-then-clean proof.
- Added manifest-scoped native adapters for Waza and claude-mem on Claude and Codex, preserving claude-mem dependency checks and shared state while gating unknown third-party plugins before mutation, ignoring bundled system plugins, aggregating failures, and verifying final state.
- Routine `update-all.sh` no longer invokes generic or direct plugin updaters; the generic Claude plugin entrypoint now delegates to manifest topology, while staged per-source entrypoints remain until final cutover.

## 2026-07-13 — Copy-Distributed Third-Party Topology
- Added manifest-owned adapters for Anthropic skills, neat-freak, and visual-explainer with complete preflight inventory, both-surface policy, non-mutating checks, idempotent reconciliation, owner-scoped cleanup, and final verification through `update-skill-topology.sh`.
- Anthropic's six managed skills and neat-freak now target both surfaces; visual-explainer keeps Claude's native plugin mechanism and a content-hashed Codex copy.

## 2026-07-13 — Repo-Owned Skill Reconciliation
- `update-skill-topology.sh` now reconciles by default, aggregates independent repo adapter failures, always verifies final managed state, and reports installs, removals, skipped unowned entries, and decisions; `--check` remains non-mutating.
- Moved `maintainer-orchestrator` to the Codex-only authoring source, retained `codex-first` as Claude-only and 21 explicit both-surface approvals, and limited first-run cleanup to disallowed copies marked `repo-skills` while preserving unmarked, other-owner, and approved entries.

## 2026-07-13 — Repo-Owned Skill Topology Preview
- Added strict versioned `skill-topology.json` policy for repo-owned source defaults and named Codex distribution exceptions.
- Added non-mutating `update-skill-topology.sh --check` with human/JSON reports, complete-plan validation, distinct recovery exit codes, temporary discovery, and stale-safe single-writer locking.

## 2026-07-13 — Routine Update Guard and Repository Verifier
- Routine `update-all.sh` runs no bulk repo-skills publication step; its black-box regression locks the supported updater order and excludes repo publication.
- Added `scripts/verify.sh` as the one local and CI verification interface for skill validation, Bash syntax, updater/copy regressions, maintainer policy, browser helper tests/build, and video-downloader smoke checks, with actionable dependency preflights.

## 2026-07-12 — AGENTS.MD Reconciliation
- Reorganized `AGENTS.MD` into Core / Routing / Project Defaults / PR-CI / Runtime Safety / Git sections, folding in reconciled upstream rules (`$codex-first` routing, `gitcrawl gh` read shim, zsh loop and `--no-gpg-sign` safety notes) while keeping the fork's own identity and internal/external disclosure rules.

## 2026-07-12 — Upstream Merge Reconciliation
- Merged `upstream/main` (steipete/agent-scripts). Kept the fork's own `AGENTS.MD`, one-skills-root-per-CLI model (ADR 0001), Python `validate-skills`, and the prior "unused skills" removals — honoring the modify/delete conflicts for `agent-transcript`, `browser-use`, `clawsweeper-status`, `clickclack`, `npm`, `one-password`, and `xurl`.
- Adopted from upstream: `maintainer-orchestrator` and `codex-first` skills, `scripts/sync-skills` and `scripts/test-maintainer-orchestrator-policy`, `browser-tools.ts` hardening, `package.json`/`bun.lock`, and the CI steps that build the browser helper and test the orchestrator worker boundary.
- Dropped upstream additions that don't fit the fork: `fleet-maintenance`, `xcode-sync`, and the broken sibling-repo symlink skills (`crabbox`, `gitcrawl`, `graincrawl`, `behavior-validator`, `session-viewer`).

## 2026-07-11 — Matt Skills Upstream Reconciliation
- `update-mattpocock-skills.sh` now reconciles the full `mattpocock/skills` set on every run, installing new skills and removing canonical and Claude-side copies deleted or renamed upstream instead of only refreshing names already present in the skills lock.
- Matt's generated ignore block moved from tracked `.gitignore` to repo-local `.git/info/exclude`, preventing upstream skill additions and renames from dirtying the worktree; the updater migrates the old tracked block after a successful sync.

## 2026-07-07 — Copy Drift Detection
- `.agent-scripts-copy` markers gain a third line: the copy's content hash (deterministic SHA-256 over non-hidden files) stamped by `install_skill_copy` at sync time. Best-effort — a valid two-line marker is still written when no `sha256sum`/`shasum` is available. All marker readers are line-addressed, so existing two-line markers stay valid and are re-stamped on their next sync.
- New `check_skill_copy_updates` in `lib-copies.sh` compares the stored hash against the current upstream source (→ upstream advanced since last sync) and the on-disk copy (→ copy hand-edited since install), reporting per skill and returning non-zero when a sync is warranted. It only reads.
- `update-khazix-skills.sh` and `update-anthropic-skills.sh` gain a `--check-updates` flag: pull the clone, report drift for their gitignored copies (both surfaces, for anthropic) without touching them, and exit non-zero as a `git diff --exit-code`-style gate. This is the only drift signal these copies have, since they are `.gitignore`d and never show in `git status`.
- Extended `tests/lib-copies-test.sh`: line-3 stamping, `compute_copy_hash` marker-independence and content-sensitivity, and `check_skill_copy_updates` upstream/tamper/missing/unstamped/empty cases. Added **sync-time hash** to `CONTEXT.md`.

## 2026-07-06 — Copy Sync Owner Markers
- Deepened the copy-sync recipe into one `sync_skill_copies` module in `lib-copies.sh` (owner, source_root, dest surface, gitignore-or-`""`, names): it installs marked copies, runs owner-keyed orphan cleanup, and regenerates the surface's `.gitignore` block behind a single interface. `update-cli-skills.sh`, `update-mattpocock-skills.sh`, `update-anthropic-skills.sh` (both surfaces), `update-khazix-skills.sh`, and `update-visual-explainer.sh` now call it instead of re-deriving the loop; `update-visual-explainer.sh` gains the orphan cleanup it never had (closes #3, subsumed by #8).
- `.agent-scripts-copy` markers are now two lines — upstream source path, then the owning updater id (`cli-skills`, `matt-skills`, `anthropic-skills`, `khazix-skills`, `visual-explainer`, `repo-skills`). Orphan cleanup keys on the owner, so `update-cli-skills.sh` and `update-mattpocock-skills.sh` (which share `~/.agents/skills` as a source and `skills/` as a surface) no longer read each other's `.gitignore` block to avoid deleting the sibling's copies. A pre-owner single-line marker is never deleted; it gets an owner line the next time its own updater re-syncs it. `update-repo-skills.sh` keeps its bespoke driver but writes and reads the two-line marker. The now-unused `gitignore_block_skill_names` cross-block reader was removed.
- Added `tests/update-khazix-skills-test.sh`; extended `tests/lib-copies-test.sh` with owner-marker, legacy-never-deleted, same-surface cross-owner protection, and `sync_skill_copies` cases; updated the cli/matt/anthropic/visual/repo suites for the two-line marker. Added **owner** to `CONTEXT.md`.

## 2026-07-06 — One Skills Root per CLI
- Root policy change: Codex now reads only `~/.agents/skills`; the tracked `~/.codex/skills → agent-scripts/skills` symlink was removed from codex-settings because Codex loaded both roots and saw duplicates of every synced skill (the Matt Pocock set, `find-skills`). New `scripts/update-repo-skills.sh` (wired into `update-all.sh`) rsyncs the repo's tracked skills into `~/.agents/skills` as marked copies; Claude Code keeps reading `skills/` live via `~/.claude/skills`. Recorded as ADR `docs/adr/0001-one-skills-root-per-cli.md`; CONTEXT.md vocabulary renamed to **Claude surface** / **Codex surface**.
- `update-repo-skills.sh` now migrates legacy `~/.codex/skills` drift into `~/.codex/skills-migrated-<timestamp>` instead of only failing the run: it moves old root symlinks, directories, symlinks, and plain pointer files while excluding `.system`, leaves `~/.agents/skills` untouched, and reports any entry it cannot move safely.
- `update-repo-skills.sh` now performs a post-sync one-root verification: the legacy root must have no non-system entries and every tracked repo skill must exist on `~/.agents/skills` as a marked copy. README records `C:\Users\<user>\.codex\skills-migrated-20260707-091501` as local evidence for the legacy backup shape, not as a test fixture.
- Added `docs/codex-skill-backup-recovery.md` for inspecting migrated backups, restoring genuine local-only skills to `~/.agents/skills`, avoiding `~/.codex/skills` double-loading, and deciding when backups can be deleted.
- The sync includes marker-scoped orphan cleanup (a skill deleted or renamed in `skills/` also disappears from the Codex surface; unmarked dirs are never touched) and `review-claudemd` was unified into one CLI-agnostic skill (CLAUDE.md/AGENTS.md, `~/.claude`/`~/.codex`), replacing the hand-adapted Codex-only variant that previously required a deny-list entry.
- `update-anthropic-skills.sh` now copies Anthropic's `docx`, `xlsx`, `pdf`, and `pptx` skills to the Codex surface as well as the Claude/repo surface, with a black-box test covering both surfaces and stale owned-copy cleanup.
- Third-party skill updaters now reuse marker-scoped orphan cleanup before regenerating their `.gitignore` blocks, so upstream-removed marked copies disappear instead of becoming trackable directories; empty enumerations still refuse cleanup.
- Review fixes: `nano-banana-pro` example paths moved off the deleted `~/.codex/skills` root to `~/.claude/skills` (Codex note included), and `review-claudemd`'s history-discovery snippet sets a concrete `CLI_DIR` default so the block runs verbatim again.
- New `tests/update-repo-skills-test.sh` black-box suite (issues #2 and #4): scratch-HOME fixtures assert marked copies for tracked skills, tracked-only enumeration, orphan cleanup on delete/rename, unmarked-dir safety, legacy drift migration for root symlinks, directories, symlinks, and pointer files, blocked-migration reporting, idempotence, fail-loud propagation, the no-rsync cp fallback, and empty-tracked-set refusal (a broken enumeration must never mass-delete the Codex surface).

## 2026-07-06 — Windows CRLF Fixes
- Fixed `update-cc-plugins.sh` to strip Windows CRLF carriage returns from installed plugin keys before calling `claude plugin update`, preventing false "not found in marketplace" skips.
- `update-mattpocock-skills.sh` now parses the skills lock with `jq` (with an explicit jq presence check) instead of Windows Python and strips CRLF from skill names before copying, preventing false missing-entry and missing-source warnings.

## 2026-07-06 — Matt Skills Block Refresh
- Refreshed the `# matt-skills` `.gitignore` block for three new upstream skills (`migrate-to-shoehorn`, `scaffold-exercises`, `setup-pre-commit`) picked up by `update-mattpocock-skills.sh`.

## 2026-07-05 — Claude Mem Bun Guard
- `update-claude-mem.sh` now checks that Bun and Astral `uv` are installed/discoverable and runnable before installing or updating claude-mem, including Scoop installs whose shims may be broken, because its hooks and vector search depend on those tools.

## 2026-07-05 — CLI Skills Cleanup Fix
- Fixed `update-cli-skills.sh` legacy Waza removal on current `skills@latest`, which rejects `--agent '*'`; the cleanup now targets the shared Codex/global skill store and has a regression check.

## 2026-07-04 — Copies Everywhere: Plugin/Skill Update Rules Enforced
- Codified the plugin & skill update rules in `CLAUDE.md` (destination principle + four source classifications) and captured the vocabulary in a new `CONTEXT.md`.
- Waza moved from the skills CLI to each CLI's plugin marketplace (umbrella `waza@waza` plugin on both Claude Code and Codex, skills namespaced `/waza:think` etc.) via new `scripts/update-waza.sh`; its 8 skills-CLI installs and 8 tracked `skills/` symlinks were removed. `update-waza-skills.sh` became `update-cli-skills.sh` — just the skills.sh global update plus untracked `find-skills` copy sync (its tracked symlink is gone too).
- All remaining third-party symlinks converted to rsynced untracked copies behind marker-delimited `.gitignore` blocks: `neat-freak` (khazix), `docx`/`xlsx`/`pdf`/`pptx` (anthropic) in `skills/`; `frontend-design`/`skill-creator`/`visual-explainer` in `~/.agents/skills`. New shared helper `scripts/lib-copies.sh` (rsync + gitignore-block regen, replaces legacy symlinks in place) supersedes the deleted `lib-links.sh`; `update-mattpocock-skills.sh` now uses it too. `update-all.sh` gained a `waza` step and the renamed `cli-skills` step.
- Post-review hardening of the copy/plugin machinery: `install_skill_copy` falls back to `cp -R` when rsync is missing (Windows Git Bash), refuses to overwrite directories it did not create (`.agent-scripts-copy` ownership marker, adopting copies older updaters generated — lib-links fallback markers and pre-marker rsync copies matching upstream), and `regen_gitignore_block` refuses to rewrite an unterminated block instead of eating `.gitignore` to EOF; `.gitignore` entries are now derived from copies on disk so a transient sync failure can't surface third-party files as trackable; `update-cli-skills.sh` bootstraps `find-skills` (vercel-labs/skills) and removes legacy tw93/Waza skills-CLI installs on machines that still have them; new `scripts/lib-plugins.sh` (anchored marketplace matching, installed-but-disabled detection) replaces the duplicated marketplace choreography in `update-waza.sh` and `update-claude-mem.sh`; new `tests/lib-copies-test.sh` covers the copy guards and gitignore regen.

## 2026-07-04 — Matt Skills as Untracked Copies
- Reworked Matt Pocock skill distribution: dropped the 22 tracked symlinks from `skills/`; new `scripts/update-mattpocock-skills.sh` (wired into `update-all.sh`) bootstraps `mattpocock/skills` with `--agent codex` and rsyncs all its entries (34, per the CLI lock file) from `~/.agents/skills` into `skills/` as gitignored copies for Claude Code, regenerating a `# matt-skills` block in `.gitignore` each run. Only `code-review` stays Codex-only (collides with Claude's built-in `/code-review`); `update-skills.sh` was renamed to `update-waza-skills.sh` and is back to Waza bootstrap + global update only.

## 2026-07-04 — Engineering Skills Config
- `update-skills.sh` now bootstraps `mattpocock/skills` (Codex-only via `--agent codex`): canonical copies in `~/.agents/skills` serve Codex; the CLI no longer writes Claude links (the 37 blanket links were removed). Claude Code instead gets a curated set of 21 tracked symlinks in `skills/` — the full engineering suite plus `tdd`, `teach`, `wizard`, `ask-matt`, `claude-handoff` — while the rest stay Codex-only: `code-review` (built-in clash), `obsidian-vault` (vs `obsidian`), `edit-article`/`writing-*` (vs Waza `write`), `grilling`/`grill-*` (vs Waza `think`), `research` (vs Waza `learn`), `loop-me` (vs built-in `loop`), `writing-great-skills` (vs `skill-creator`), `git-guardrails-claude-code` (repo has its own guardrails), and the TypeScript-course-specific `scaffold-exercises`/`migrate-to-shoehorn`/`setup-pre-commit`.
- Replaced the repo's own `handoff` skill with a symlink to Matt Pocock's `handoff` (`~/.agents/skills/handoff`, installed by the skills CLI); the old version remains in git history.
- Ran `/setup-matt-pocock-skills`: added project-scoped `CLAUDE.md` (root `AGENTS.MD` stays global-only) with the `## Agent skills` pointer block, plus `docs/agents/{issue-tracker,triage-labels,domain}.md` — GitHub Issues via `gh` (external PRs not a triage surface), default five-label triage vocabulary, single-context domain docs.

## 2026-07-04 — Windows Update Script Fixes
- Updated Claude plugin refresh to parse installed plugins with `jq`; added a shared link helper for update-all skill refreshes that uses tracked Git symlink entries for repo skills and guarded copy fallback for Codex-only skill links; skipped Codex npm/plugin reinstalls when the installed version already matches; retried transient Codex marketplace refresh failures.

## 2026-07-03 — Rules Cleanup
- Removed the dead `gitcrawl gh` shim reference from `AGENTS.MD` (tool no longer exists on this machine); kept the standalone `gh api search/* --method GET` rule. Synced the same edit into `codex-settings/AGENTS.md`.

## 2026-07-03 — claude-mem Updater
- Added `scripts/update-claude-mem.sh`: installs/updates `thedotmack/claude-mem` for both Claude Code (marketplace `thedotmack`, `claude plugin marketplace add/update` + `claude plugin install/update`) and Codex (marketplace `claude-mem-local`, `codex plugin marketplace add/upgrade` + `codex plugin add`) purely via each CLI's plugin marketplace — no npx installer. Wired it into `scripts/update-all.sh` with its own summary line.

## 2026-07-03 — anthropic-skills Updater
- Added `scripts/update-anthropic-skills.sh`: clones/pulls `anthropics/skills` into `~/Projects/anthropic-skills` and links `frontend-design`, `docx`, `xlsx`, `pdf`, `pptx`, and `skill-creator` into `skills/` with tracked relative symlinks so they follow pulls. Wired it into `scripts/update-all.sh` with its own summary line.
- `frontend-design` and `skill-creator` now link into `~/.agents/skills` (Codex-only, visual-explainer style): Claude Code ships both via plugins and reads only the shared `skills/` dir, while Codex reads `~/.agents/skills` directly, so Codex tracks the upstream clone without duplicating the plugins.

## 2026-07-03 — khazix-skills Updater
- Added `scripts/update-khazix-skills.sh`: clones/pulls `KKKKhazix/khazix-skills` under `~/Projects` and links its `neat-freak` skill into `skills/` with a tracked relative symlink so it follows pulls. Wired it into `scripts/update-all.sh` with its own summary line.

## 2026-07-03 — CI Gates + Broken Skill Symlink
- CI now runs `scripts/validate-skills` (skill front matter) alongside the existing shell-syntax and transcript smokes.
- Removed the broken `skills/video-use` symlink; its target repo (`~/Projects/video-use`) no longer exists. Dropped it from the README skill list.
- Removed the broken `skills/improve-claude-md` symlink; its target (`~/.agents/skills/improve-claude-md`) no longer exists (superseded by the `review-claudemd` skill).

## 2026-07-02 — Codex-only visual-explainer Link
- Updated `scripts/update-visual-explainer.sh` to link visual-explainer under Codex's user skill root, `~/.agents/skills/visual-explainer`, and stop copying prompts or touching Claude Code.

## 2026-07-02 — Remove Codex Plugin Marketplace Updater
- Removed the obsolete Codex plugin marketplace updater, its `update-all` step, and its test because Codex should not refresh Claude plugin marketplaces as if those plugins were directly usable.

## 2026-07-01 — visual-explainer Updater
- Added `scripts/update-visual-explainer.sh`: clones/pulls `nicobailon/visual-explainer` under `~/Projects` (no `/tmp`), links the skill into `~/.codex/skills` with a relative symlink so it tracks pulls, and copies its prompt templates into `~/.codex/prompts`. Wired it into `scripts/update-all.sh` with its own summary line.

## 2026-06-20 — Video Use Skill Symlink
- Added `skills/video-use` as a tracked repo-owned skill symlink.

## 2026-06-19 — Agent Skills Updater
- Added `scripts/update-skills.sh` (bootstraps the Waza skill package `tw93/Waza` via `npx skills` when missing, then `skills update --global`) and wired it into `scripts/update-all.sh` as a third step. Treats the skills CLI's `Failed to …` output as a failure since the CLI still exits 0 on partial failures.

## 2026-06-16 — Agent Update Scripts
- Added `scripts/update-agents.sh` (updates Claude Code via `claude update` and Codex via `npm install -g @openai/codex`) and `scripts/update-all.sh` orchestrator that also runs `update-cc-plugins.sh`, runs every step without fail-fast, and prints a pass/fail summary. Written in bash (portable to Windows git bash).

## 2026-05-28 — 1Password Timeout Escalation
- Added AGENTS guidance to use `sag` to call Peter aloud when interactive 1Password unlock/sign-in times out, keeping the tmux session alive for retry.

## 2026-05-26 — Browser Network Capture
- Added `network` to `scripts/browser-tools.ts` for tailing DevTools request, response, and failure events from the active tab, with resource-type filters, color control, one-shot captures, and follow mode. Thanks @mvanhorn.

## 2026-05-25 — Agent Skills Origin
- Added `wrangler` skill for Cloudflare account routing, current Wrangler flags, KV/tail pitfalls, and serial command hygiene.
- Updated `skill-cleaner` to realpath-dedupe roots, keep Dropbox archives opt-in, print Codex-rule GPT-5.5 2% budget usage, scope disabled-plugin parsing correctly, and rank duplicate delete suggestions by body similarity with Codex/system copies preferred.
- Added `skill-cleaner` for auditing loaded Codex/OpenClaw skills, duplicate copies, recent usage, and prompt-budget description candidates.
- Renamed release workflow skills to the `release-*` convention and moved product-specific release skills into their owning repos.
- Added AGENTS guidance that `../agent-skills` means `openclaw/agent-skills`, plus local `handoff` skill routing.

## 2026-05-24 — 1Password Item Lookup
- Updated `one-password` to allow explicit vault-scoped metadata search for fuzzy/screenshot-driven item lookup before exact field reads.

## 2026-05-23 — Skill Description Budget
- Shortened skill frontmatter descriptions to terse trigger phrases so the skills prompt budget keeps useful routing hints without filler prose.
- Updated `gog` auth guidance to preserve broad user OAuth scopes during reauth and rely on command guards for scoped execution.

## 2026-05-22 — Browser UI Verification
- Added hard guidance to verify screenshot/live UI bugs through the existing Chrome `$browser-use` path, including one-shot Peekaboo acceptance for visible Chrome attach alerts and no silent Playwright fallback for login/profile-dependent pages.

## 2026-05-22 — npm Release Auth
- Updated `npm` to treat explicit release/publish requests as consent for the expected desktop 1Password npm auth prompt when service-account access cannot read `npmjs`, while still stopping on missing or ambiguous credentials.

## 2026-05-22 — Auto Review Skill
- Replaced the old `codex-review` skill with `autoreview`, keeping Codex as the default/recommended review engine while adding structured findings, prompt/dataset inputs, tool/web-search review context, and security-aware checks.

## 2026-05-21 — Mac App Release Skill
- Added `release-mac-app` skill and `mac-release` helper so Sparkle appcast, key validation, GitHub release asset checks, and release closeout are shared while app metadata stays in each repo’s `.mac-release.env`.

## 2026-05-20 — Browser Login Automation
- Updated `browser-use` to prefer existing Chrome for login-heavy sites because isolated profiles trigger captcha/device checks.

## 2026-05-20 — OpenClaw Deployment Account
- Added AGENTS routing to require `service@openclaw.org` accounts for OpenClaw deployments.

## 2026-05-20 — Things Todo Skill
- Added `things-todo` skill for Things 3 todo CRUD through the `things` CLI with auth-token handling, JSON/read-back verification, and no direct DB-write guidance.

## 2026-05-20 — Reminders Skill
- Added `reminders` skill for Apple Reminders CRUD through the `rem` CLI with JSON/read-back verification and macOS permission notes.

## 2026-05-20 — GitHub Triage Skill Detail
- Updated `github-project-triage` to summarize each issue/PR with fit, risk, proof, blockers, next action, and contributor trust signals.
- Added a bundled `github-activity.sh` helper for repo/global GitHub author activity checks during triage.

## 2026-05-20 — Codex Review Autoreview Trigger
- Updated `codex-review` skill description to include `autoreview` for routing/search.

## 2026-05-18 — 1Password Exact Field Reads
- Updated `one-password` to avoid tmux window-index assumptions and document exact-label JSON extraction when `op --field` resolves an ambiguous concealed field.

## 2026-05-18 — SSH Doctor Skill
- Added `ssh-doctor` for Remote Login diagnosis, launchd sshd pre-auth closes, stale `sshd-session` cleanup, and safe OP profile token block checks.

## 2026-05-18 — 1Password Service Account Priority
- Updated `one-password` to prefer scoped service-account access before interactive desktop-app sign-in and to ask before fallback when scoped access is missing.

## 2026-05-18 — Browser Reattach Defaults
- Updated `browser-use` to call the default mcporter `chrome-devtools` reattach target without a temporary config file.
- Added browser-use mcporter config notes for diagnosing blank/isolated Chrome attachments and restoring the reattach config.

## 2026-05-18 — Lean Fix Guidance
- Added AGENTS guidance to prefer clean bounded refactors over tiny shims and avoid compat/edge-case scaffolding except for real public/API, upgrade, security, or production states.

## 2026-05-16 — Codex Review Gitcrawl Repair
- Extended `codex-review` Gitcrawl recovery guidance to inspect portable manifest, source/runtime DB health, and portable-store status before live fallback.
- Updated `codex-review` to run `gitcrawl doctor --json` for malformed local Gitcrawl DB errors before falling back to live GitHub reads.

## 2026-05-16 — GitHub Project Triage Scope
- Updated `github-project-triage` to default broad queue scans to `steipete` and `openclaw`, sort PR triage by PR count, and preserve RepoBar order when summarizing.

## 2026-05-14 — Video Transcript Dependency Update
- Updated `video-transcript-downloader` to `youtube-transcript-plus` 2.0.0.

## 2026-05-14 — Codex Review Finding Detection
- Updated `codex-review` to capture review output, report elapsed time, fail on reported P0-P3 findings, and treat empty review output as non-clean.

## 2026-05-14 — Codex Review Full Access
- Added `codex-review --full-access` for nested review runs that need localhost bind/listen tests without sandbox noise.

## 2026-05-14 — GitHub Search Shim Guidance
- Added AGENTS guidance to prefer shimmed `gh` / `gitcrawl gh` for broad reads and avoid raw Search API POST mistakes.

## 2026-05-14 — Codex Review Base Caveat
- Documented that `codex review --base` must not include an inline prompt; use a separate follow-up pass for custom instructions.
- Clarified that committed or PR branch review must use branch/base mode, not `--uncommitted` / local mode.

## 2026-05-14 — Codex Review Loop Guidance
- Clarified that `codex-review` should iterate until no accepted findings remain and document intentional rejections with useful inline comments when warranted.

## 2026-05-14 — README Skills Overview
- Rewrote the README around agent instructions, skills, helper scripts, and sync expectations; removed stale copied-origin notes.

## 2026-05-14 — Codex Review Skill
- Added a `codex-review` skill and helper for closeout reviews, with stdout-only default output and subagent filtering guidance for noisy review output.

## 2026-05-13 — Checkout Discipline
- Added CLI checkout/worktree guardrails: stay in repo cwd by default, never create worktrees unless asked, and treat sibling checkouts under `~/Projects` as user-managed.

## 2026-05-13 — Skill Metadata Guardrails
- Added generic skill-description guidance and quieter browser recovery notes to reduce noisy auth prompts and token-heavy skill metadata.

## 2026-05-11 — clawmac GUI Access Note
- Documented the Peekaboo through Jump Desktop workflow for clawmac GUI prompts and Chrome Safe Storage verification.
- Documented `crabmac` as Peter's typo/alias for `clawmac`.

## 2025-12-22 — Remove Custom rm Shim
- Dropped `bin/rm` and `scripts/trash.ts`; rely on the system `trash` command for recoverable deletes.

## 2025-12-17 — Remove Runner; Keep Guardrails
- Removed the `runner` wrapper and `scripts/runner.ts` now that modern Codex sessions handle long-running/background work directly.
- Kept the safety-critical bits as standalone shims: `bin/rm` (moves deletes to Trash via `scripts/trash.ts`).
- Dropped the `find -delete` interception and the `bin/sleep` shim.

## 2025-12-02 — Release Preflight Helpers
- Added shared release helpers in `release/sparkle_lib.sh`: clean working-tree check, Sparkle key probe, changelog finalization/notes extraction, and appcast monotonicity guard for version/build.
- Documented the helper functions in `docs/RELEASING-MAC.md` so Trimmy/CodexBar-style release scripts can reuse them.

## 2025-11-18 — Console Log Capture
- Added `console` command to `scripts/browser-tools.ts` for capturing and monitoring Chrome DevTools console output with real-time formatting, type filtering (log, error, warn, etc.), continuous follow mode, and configurable timeouts with automatic object serialization.

## 2025-11-22 — Search & Content Extraction
- Added `search` and `content` commands to `scripts/browser-tools.ts` for Google SERP scraping with optional readable markdown extraction and single-URL readability output, leveraging the existing DevTools-connected Chrome instance.
- `eval` now supports `--pretty-print` to inspect complex objects with indentation and colors.

## 2025-11-15 — Chrome Browser Tools
- Added `scripts/browser-tools.ts`, a DevTools-ready Chrome helper copied from the Oracle repo so agents can inspect, screenshot, and terminate sessions without dragging in the full CLI. The workflow is inspired by Mario Zechner’s [“What if you don’t need MCP?”](https://mariozechner.at/posts/2025-11-02-what-if-you-dont-need-mcp/).
- Documented the new helper in the README so downstream repos know how to run `pnpm tsx scripts/browser-tools.ts --help`.

## 2025-11-16 — Browser Tools Pipe Detection
- Updated `scripts/browser-tools.ts` to enumerate and kill Chrome instances started with `--remote-debugging-pipe` (the default for Peekaboo/Tachikoma) in addition to the classic `--remote-debugging-port`. List/kill now show “debugging pipe” when no port exists and still fetch tab metadata when it does.
- README now notes the optional `NODE_PATH=$(npm root -g)` trick so the helper can run from bare copies of the repo without a local `package.json`.

## 2025-11-14 — Compact Runner Summaries
- The runner's completion log now defaults to a compact `exit <code> in <time>` format so long commands don't repeat the entire input line.
- Added the `RUNNER_SUMMARY_STYLE` env var with `compact` (default), `minimal`, and `verbose` options so agents can pick how much detail they want without editing the script.
- Timeout heuristics now understand both `pnpm` and `bun` invocations automatically, so long-running Bun scripts/tests get the same guardrails without repo-specific patches.
- `sleep` invocations longer than 30 seconds are clamped to the 30s ceiling instead of erroring, which keeps wait hacks working while still honoring the AGENTS.MD limit.

## 2025-11-08 — Sleep Guardrail & Git Shim Refresh
- Runner now rejects any `sleep` argument longer than 30 seconds, mirroring the AGENTS rule and preventing long blocking waits.
- Added `bin/sleep` so plain `sleep` calls automatically route through the runner and inherit the enforcement without extra flags.
- Simplified `bin/git` to delegate directly to the runner + system git, eliminating the bespoke policy checker while keeping consent gates identical.

## 2025-11-08 — Guardrail Sync & Docs Hardening
- Synced guardrail helpers with Sweetistics so downstream repos share the same runner, docs-list helper, and supporting scripts.
- Expanded README guidance around runner usage, portability, and multi-repo sync expectations.
- Added committer lock cleanup, tightened path ignores, and refreshed misc. helper utilities (e.g., `toArray`) to reduce drift across repos.

## 2025-11-08 — Initial Toolkit Import
- Established the repo with the Sweetistics guardrail toolkit (runner, git policy enforcement, docs-list helper, etc.).
- Ported documentation from the main product repo so other projects inherit the identical safety rails and onboarding notes.
