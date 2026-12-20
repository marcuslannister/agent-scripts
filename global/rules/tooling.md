# Tools and task routing

## Anvil MCP servers

When the Anvil tools are exposed, prefer them over built-in `Read`, `Edit`, and `Write` for work that they fit, because they return or change only the part that you need. If Anvil is not available, use the built-in tools.

- The two server names are crossed. `mcp__anvil__*` holds only the eval tools (`emacs-eval*`, `nelisp-eval*`). All other tools are in `mcp__anvil-emacs-eval__*`.
- Run shell commands in `Bash`, not through `mcp__anvil-emacs-eval__shell-run` or Elisp, because the permission rules check only `Bash` commands.
- Read a large file, or an `.el`, `.org`, or `.md` file, with `file-outline` first. Then read only the section that you need.
- Use the `sexp-*` tools for Emacs Lisp, and run `sexp-verify` after an edit. Use the `data-*` tools for JSON.
- Edit `.org` files with built-in `Read` and `Edit`. The Anvil `org-*` tools are off, because they conflicted with open Emacs buffers ([shell.md](~/.claude/agent-rules/shell.md)).
- Run Elisp that can take 1 second or more with `mcp__anvil__emacs-eval-async`, because a synchronous call blocks Emacs and every other Anvil call. Use the eval tools, not `emacsclient -e`.
- For batch edits, output compression, cron tasks, and worker pools, use the `anvil-advanced-ops` skill.

## Command-line tools

- If the repository has `.codegraph/`, search code with CodeGraph first (`codegraph_explore` or `codegraph explore "<symbols or question>"`). Without it, skip CodeGraph: only the user decides whether to index a repository.
- Use `rg`, `fd`, `sd`, and `eza` in place of `grep`, `find`, `sed -i`, and `ls`, unless only the older tool can do the operation. Use `sd` only for one-line patterns.
- Delete files with `trash <path>`. `rm`, `mv`, and `cp` are interactive aliases and hang when the target exists. Details: [shell.md](~/.claude/agent-rules/shell.md).

## Route work

- Web research or reading a web page: read [web.md](~/.claude/agent-rules/web.md) first.
- Private or historical questions: search local archives first. For current-state questions, also check that the facts are current.
- When a subagent or delegated worker reports back, check its evidence before you accept it.
- In Claude Code, run each parallel or lasting job as a separate harness task with `run_in_background: true`, one task for each target. A job that you detach with `&` does not report its result.
