# Tools and task routing

## Anvil MCP servers (default when exposed)

When `mcp__anvil__*` and `mcp__anvil-emacs-eval__*` are exposed in the current runtime, prefer them over built-in `Read`, `Edit`, `Write`, and `Bash` whenever an Anvil tool fits the task. The two server names are inverted against their tool sets; always use the exact prefix below:

- `mcp__anvil__*`: Emacs Lisp evaluation only (`mcp__anvil__emacs-eval`, `mcp__anvil__emacs-eval-async`, `mcp__anvil__emacs-eval-jobs`, `mcp__anvil__emacs-eval-result`, `mcp__anvil__nelisp-eval`, `mcp__anvil__nelisp-eval-reset`).
- `mcp__anvil-emacs-eval__*`: all other Anvil tools (`git-*`, `file-*`, `sexp-*`, `data-*`, `http-*`, `browser-*`, `cron-*`, `shell-*`, `context-*`, `disclosure-*`).
- Never call `mcp__anvil-emacs-eval__org-*` (`org` module is off in Emacs and blocked by permissions). Read `.org` outlines with `mcp__anvil-emacs-eval__file-outline` (`format="org"`), and edit `.org` files with built-in `Read` and `Edit`. Details: [shell.md](~/.claude/agent-rules/shell.md).

## Find and read code

1. If the repository has `.codegraph/`, run CodeGraph (`codegraph_explore` or `codegraph explore "<symbols or question>"`) first. Without `.codegraph/`, skip it; only the user decides whether to index a repository.
2. When `mcp__anvil-emacs-eval__*` is exposed, read large files and `.el`, `.org`, or `.md` files with progressive disclosure instead of full-file reads: `mcp__anvil-emacs-eval__file-outline` -> `mcp__anvil-emacs-eval__file-read-snippet` -> `mcp__anvil-emacs-eval__file-read` (or `mcp__anvil-emacs-eval__file-read-delta` after edits). Use `mcp__anvil-emacs-eval__defs-index` and `mcp__anvil-emacs-eval__code-extract-pattern` for structural symbol lookups.
3. For `.el` files, inspect forms with `mcp__anvil-emacs-eval__sexp-read-file`, `mcp__anvil-emacs-eval__sexp-surrounding-form`, and `mcp__anvil-emacs-eval__sexp-macroexpand`. For JSON or structured data files, query keys and paths with `mcp__anvil-emacs-eval__data-list-keys` and `mcp__anvil-emacs-eval__data-get-path` instead of `Bash` with `jq` or `python3`.
4. To locate file names or plain text across a tree, use `rg` and `fd` (or `mcp__anvil-emacs-eval__shell-run` when output is large).

## Edit files

When `mcp__anvil-emacs-eval__*` is exposed, prefer Anvil edit tools over built-in `Edit` and `Write` (fall back to built-in file tools only for `.org` files or when Anvil is unavailable):

- Emacs Lisp (`.el`): use `mcp__anvil-emacs-eval__sexp-replace-defun`, `mcp__anvil-emacs-eval__sexp-replace-call`, `mcp__anvil-emacs-eval__sexp-rename-symbol`, and `mcp__anvil-emacs-eval__sexp-wrap-form`, then check syntax with `mcp__anvil-emacs-eval__sexp-verify`.
- Structured JSON and data: use `mcp__anvil-emacs-eval__data-set-path`, `mcp__anvil-emacs-eval__data-delete-path`, and `mcp__anvil-emacs-eval__json-object-add`.
- Multi-edit and general files: use `mcp__anvil-emacs-eval__file-batch` for multiple edits in one file, `mcp__anvil-emacs-eval__file-batch-across` across files, and `mcp__anvil-emacs-eval__file-replace-string`, `mcp__anvil-emacs-eval__file-replace-regexp`, `mcp__anvil-emacs-eval__file-insert-at-line`, `mcp__anvil-emacs-eval__file-delete-lines`, `mcp__anvil-emacs-eval__file-append`, `mcp__anvil-emacs-eval__file-create`, or `mcp__anvil-emacs-eval__file-ensure-import` for targeted changes.
- Avoid repeated full-file reads and repeated Elisp patterns; switch to a targeted Anvil tool immediately.

## Git, HTTP, Emacs eval, and shell commands

- Standalone Git reads: prefer `mcp__anvil-emacs-eval__git-status`, `mcp__anvil-emacs-eval__git-log`, `mcp__anvil-emacs-eval__git-diff-names`, `mcp__anvil-emacs-eval__git-diff-stats`, `mcp__anvil-emacs-eval__git-head-sha`, `mcp__anvil-emacs-eval__git-repo-root`, `mcp__anvil-emacs-eval__git-branch-current`, and `mcp__anvil-emacs-eval__git-worktree-list`. Keep `Bash` for `git diff -- <path>`, `git diff --check`, and write chains (commit, push, verify).
- Plain HTTP GET or HEAD: prefer `mcp__anvil-emacs-eval__http-fetch`, `mcp__anvil-emacs-eval__http-fetch-batch`, or `mcp__anvil-emacs-eval__http-head`. Keep `curl` when you need flags `http-fetch` lacks (`-H`, `-m`, `-o`, `-w`, `-6`, `--resolve`).
- Emacs evaluation and cron: run fast (`<1s`) queries with `mcp__anvil__emacs-eval` or `mcp__anvil__nelisp-eval` (do not spawn `emacsclient -e` in `Bash`). Run operations that can take `>=1s` with `mcp__anvil__emacs-eval-async`, and poll `mcp__anvil__emacs-eval-jobs` and `mcp__anvil__emacs-eval-result`. Check `mcp__anvil-emacs-eval__cron-list`, `mcp__anvil-emacs-eval__cron-status`, and `mcp__anvil-emacs-eval__cron-run` before writing ad-hoc check scripts. Use the `anvil-advanced-ops` skill for worker pools and heavy jobs.
- Verbose foreground commands: when `mcp__anvil-emacs-eval__shell-run` or `mcp__anvil-emacs-eval__shell-tee-grep` is exposed, prefer them over `Bash` for noisy foreground runs (`pytest`, `ert-batch`, `emacs-batch`, `make`, `git diff`, `rg`, `gh`), and recover raw output only when needed via `mcp__anvil-emacs-eval__shell-tee-get`. Compress large non-shell payloads with `mcp__anvil-emacs-eval__context-compress` and `mcp__anvil-emacs-eval__context-retrieve`. Every Git, secret, and file-deletion rule applies equally to `shell-run` and `Bash`. Keep `Bash` for background jobs (`run_in_background: true`), interactive tools, or runtimes without Anvil.
- Modern CLI tools: use `rg`, `fd`, `sd`, and `eza`, not `grep`, `find`, `sed -i`, or `ls` (except `grep` after `|` when needed, or when the modern tool cannot express the exact operation). Use `sd` only for one-line patterns. Delete files with `trash <path>`; `rm`, `mv`, and `cp` are interactive aliases (`rm -i`, `mv -i`, `cp -av`) and hang when the target exists. Details: [shell.md](~/.claude/agent-rules/shell.md).

## Route work

- Web research or reading a web page: read [web.md](~/.claude/agent-rules/web.md) first.
- Private or historical questions: search local archives first. For current-state questions, also check that the facts are current.
- When a subagent or delegated worker reports back, check its evidence before you accept it.
- In Claude Code, run each parallel or lasting job as a separate harness task with `run_in_background: true`, one task for each target. Never detach lasting work with `&`. Run quick commands in the foreground.
