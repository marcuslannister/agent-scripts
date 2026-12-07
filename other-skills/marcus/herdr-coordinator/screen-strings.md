# Screen strings

The agent screen text that `wait-settled.sh` and `dispatch.sh` depend on. Update this file when you change `dialog=`, `busy=`, `result=`, or the wrap join.

All dates are 2026-12-02. Source: **live** = seen on a real screen. **binary only** = found by text search in the installed CLI, never seen on a screen. **source only** = the same, in JavaScript source.

## Dialogs (`dialog=`, both scripts)

The match ignores case (`rg -i`). A dialog that Herdr shows as `blocked` needs no pattern. The pattern is for a dialog that shows as `idle` or `done`.

| Pattern | Screen text | Agent | Herdr state | Source |
|---|---|---|---|---|
| `need review` | `Hooks need review` (startup) | Codex 0.173.0 | `idle` | live |
| `Do you want to proceed` | `Do you want to proceed?` (permission) | Claude Code 2.1.335 | `blocked` | live |
| `Trust this folder` | `Quick safety check: Is this a project you created or one you trust? …`, options `❯ No, exit` (selected) and `Yes, I trust this folder`; matches only when case is ignored | Claude Code 2.1.335 | `blocked` | live |
| `Trust this folder` | `Trust this folder? Codex can read, edit, and run files here, …` | Codex 0.173.0 | not seen | binary only |
| `Do you trust` | `Do you trust the contents of this project?`, options `> Yes, I trust this folder` and `No, exit` (2026-12-06) | agy 1.5.25 | `blocked` | live |

Dialogs that the pattern does not match:

| Screen text | Agent | Herdr state | Source |
|---|---|---|---|
| `Would you like to run the following command?` | Codex 0.173.0 | `blocked` | live |
| Question dialog, ends with `Enter to select · ↑/↓ to navigate · Esc to cancel` | Claude Code 2.1.335 | `blocked` | live |
| `Trust project folder?` | Pi 1.7.0 | not seen | source only |

## Still running (`busy=`, `wait-settled.sh`, visible screen)

Claude Code adds this to the line under a finished turn: `✻ Brewed for 5s · done 8:53 PM · 1 shell, 1 monitor still running`. The pattern matches the last item of the list.

| Form | Source |
|---|---|
| `1 shell, 1 monitor still running` | live, Claude Code 2.1.335 |
| `shell` or `shells` as the last item, and `monitors` | no capture |
| `background agent still running`, `background agents still running` | binary only, Claude Code 2.1.335 |

## Reply prefix (`result=`, `wait-settled.sh`)

The pattern takes any characters before `RESULT` that are not letters or digits.

| Prefix | Agent | Source |
|---|---|---|
| `⏺ ` | Claude Code 2.1.335 | live |
| `• ` | Codex 0.173.0 | live |
| a backtick | any | test case only |

## Wrapped RESULT line (the `jq` join, `wait-settled.sh`)

- Live, Claude Code 2.1.335, pane 152 columns: the TUI breaks the reply before `summary=` and indents the next line by two spaces. `--source recent-unwrapped` does not join the two lines.
- Test case only: a break before `commit=`.
- Not seen: a Codex wrap.
- Not joined: a break before `round=`, or inside the summary path.
