# GitHub, CI, and shipping

## GitHub commands

- Use `gh` for GitHub facts. Do not use web search for pull request or issue references.
- Use `--json <fields>` for every `gh` read so output stays structured and compact. Exceptions: `gh pr diff` and run logs (`--log`, `--log-failed`) have no JSON output.
- Avoid `gh api --paginate`; page manually or ask the user before pulling a full list.
- For personal repositories, push and write with the repository owner's account. Check the active account before writing.

## Pull requests

- For a pasted GitHub issue or PR URL, first run `git status -sb`.
- If the tree is dirty, report this before making changes. A URL alone does not authorize a push or pull.
- Prefer a fix or rewrite PR, then merge it. Do not close the PR and commit a duplicate directly.
- Review and improve generated code before merging it. Rewrite it fully if this makes it simpler.
- `rewrite commits + land`: simplify the commit stack. Keep only the agreed focused proof. Force-push, then merge.
- For that workflow, refine PR-body proof or monitor CI only when asked.
- After `land`, check out `main`. Run `git pull --ff-only`, then `git status -sb`. Report the result.

## Issues and CI

- If an issue is fixed on `main` with proof, comment with the proof and commit or PR. Then close it.
- A repository has no CI by default. Only the repositories in the next line have CI. Do not add CI to another repository unless I ask.
- CI with local runners: `agent-scripts` and `emacs.d`. The runners are my machines `x230` (Linux, `sh`) and `nuc8` (Windows 10, PowerShell, no WSL). Checkouts: `~/Projects/agent-scripts` on both; `emacs.d` is `~/.emacs.d` on `nuc8` and `~/Projects/emacs.d` on `x230`.
- Do not use GitHub CI. Do not wait for GitHub Actions runs or report them, also in a repository that has `.github/workflows/`.
- For an `agent-scripts` ship, skip local CI only when every path changed from `@{upstream}` (before the push) to `HEAD` is a modified file, not an added, deleted, or renamed one, in this list: `CHANGELOG.md`, `README.md`, `GLOSSARY.md`, `docs/**/*.md`. Reason: `verify.sh` also checks other Markdown files, such as `SKILL.md` files, `INDEX.md`, and the upstream snapshot.
- To run local CI, connect with `ssh`. On `nuc8`, run the scripts in a Git Bash login shell (`& "C:\Program Files\Git\bin\bash.exe" -l -s`), not in PowerShell. In each checkout, run `git status -sb`, then `git pull --ff-only`, then the tests: `agent-tooling/verify.sh` for `agent-scripts` (after the install steps of `.github/workflows/ci.yml`), and `./test-startup.sh` and each `tests/*.el` file for `emacs.d`. If a checkout has local changes or cannot fast-forward, stop on that checkout and report it. Run the two machines at the same time.
- `fix ci` authorizes pull, commit, and push. Fix and run local CI again until it passes.

## Shipping and releases

- Only the user can start `ship`, by asking in the current task. Task completion does not authorize shipping.
- `ship` means: update the changelog, make grouped commits, push, then pull. If the repository has CI (see Issues and CI), run its local CI on `x230` and `nuc8`, and report "shipped" only when both pass. Report by name each machine that failed, could not be reached, or cannot run the tests. If it has no CI, report "shipped, no CI". If the skip rule above applies, report "shipped, CI skipped (docs only)".
- Publish a version or artifact only after an explicit `release` or `publish` request. A tag or push is not a release.
- Before finishing a release, check that the docs and notes contain the current changelog. Fix missing or stale content.
- Match the existing changelog style. Prefer one-line bullets. Do not wrap prose manually. Thank `@login` for user-visible work by other people. Do not thank the repository owner for their own changes.
