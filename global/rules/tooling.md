# Tools and task routing

## Find code

1. If the repository has `.codegraph/`, use CodeGraph (`codegraph_explore` or `codegraph explore "<symbols or question>"`) before other code searches or reads. Without `.codegraph/`, skip it. Only the user decides whether to index a repository.
2. Otherwise, locate files with `rg` and `fd`, then read the files found.

## Commands

- Use `rg`, `fd`, `sd`, and `eza`, not `grep`, `find`, `sed -i`, or `ls`. Hooks block or rewrite the classic tools. A blocked command does not run at all, including its other segments: fix it, then run the full command again. Details: [shell.md](~/.claude/agent-rules/shell.md).
- Use `sd` only for one-line patterns. For multi-line replacements, use `Edit` or `file-replace-string`.
- Delete files with `trash <path>`. `rm`, `mv`, and `cp` are interactive aliases (`rm -i`, `mv -i`, `cp -av`) and hang when the target exists. To replace a file, use the Write tool or `cat new > target`.

## Anvil MCP servers

When Anvil MCP tools are exposed in the current runtime, use the exact server prefix below. The two server names are inverted against their tool sets; do not guess the prefix from the server name.

- `mcp__anvil__*`: Emacs eval only (`emacs-eval`, `emacs-eval-async`, `emacs-eval-jobs`, `emacs-eval-result`, `nelisp-eval`, `nelisp-eval-reset`).
- `mcp__anvil-emacs-eval__*`: all other Anvil tools (`git-*`, `file-*`, `http-*`, `sexp-*`, `browser-*`, `cron-*`, `shell-*`, `data-*`, `context-*`, `disclosure-*`).
- Never use Anvil org MCP tools (`org` module is off in Emacs and blocked by permissions). Edit `.org` files with `Read` and `Edit`. The reason is in [shell.md](~/.claude/agent-rules/shell.md).

## Git state and HTTP

When `mcp__anvil-emacs-eval__*` tools are exposed, prefer them over Bash for standalone Git reads and plain HTTP GET or HEAD requests (no hook enforces this; choose them directly):

- Standalone Git reads: use `mcp__anvil-emacs-eval__git-status`, `git-log`, `git-diff-names`, `git-diff-stats`, `git-head-sha`, `git-repo-root`, `git-branch-current`, and `git-worktree-list` (one call per read). Keep Bash for `git diff -- <path>`, `git diff --check`, and chains that also run other commands (such as commit, push, then verify).
- Plain HTTP GET or HEAD: use `mcp__anvil-emacs-eval__http-fetch` or `mcp__anvil-emacs-eval__http-head`. Keep `curl` when you need options that `http-fetch` lacks (`-H`, `-m`, `-o`, `-w`, `-6`, `--resolve`).

## Edit files

When `mcp__anvil-emacs-eval__*` tools are exposed in the current runtime, use them as below; otherwise use the runtime's built-in file edit tools.

- Three or more edits in one file: use `mcp__anvil-emacs-eval__file-batch`. Do not make separate calls for one logical edit.
- Otherwise use `file-replace-string`, `file-replace-regexp`, `file-insert-at-line`, `file-delete-lines`, or `file-append` under `mcp__anvil-emacs-eval__`. Built-in `Edit` is also allowed for small changes.
- Avoid repeated full-file reads and repeated elisp patterns. When you see one of these patterns during a task, change to a targeted tool immediately.
- Run heavy Emacs operations with `mcp__anvil__emacs-eval-async`, and poll with `mcp__anvil__emacs-eval-jobs` and `mcp__anvil__emacs-eval-result`. For worker pools, scheduled tasks, and large output, use the `anvil-advanced-ops` skill.

## Route work

- Web research or reading a web page: read [web.md](~/.claude/agent-rules/web.md) first.
- Private or historical questions: search local archives first. For current-state questions, also check that the facts are current.
- When a subagent or delegated worker reports back, check its evidence before you accept it.
- In Claude Code, run each parallel or lasting job as a separate harness task with `run_in_background: true`, one task for each target. Never detach lasting work with `&`. Run quick commands in the foreground.
