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
- `fix ci` authorizes pull, commit, and push. Use `gh run list/view --json ...`.
- Fix and rerun until CI passes. Increase the wait between status checks.

## Shipping and releases

- Only the user can start `ship`, by asking in the current task. Task completion does not authorize shipping.
- `ship` means: update the changelog, make grouped commits, push, then pull. Then check CI with `gh run list --commit "$(git rev-list -1 HEAD)" --json name,status,conclusion`, and report "shipped" only when every run is green. Report a run that is still in progress or failed by name. A short SHA lists no runs.
- Before each push to the default branch, check its last CI: `gh run list --branch <default> --limit 5 --json name,conclusion,headSha`. If a run is red, push only the fix for it, or name the red run and ask the user. Reason: each push on a red branch adds one more red run, and one bug once cost 3. A runner fault (for example "job was not acquired") does not block: rerun it with `gh run rerun <id> --failed`.
- Publish a version or artifact only after an explicit `release` or `publish` request. A tag or push is not a release.
- Before finishing a release, check that the docs and notes contain the current changelog. Fix missing or stale content.
- Match the existing changelog style. Prefer one-line bullets. Do not wrap prose manually. Thank `@login` for user-visible work by other people. Do not thank the repository owner for their own changes.
