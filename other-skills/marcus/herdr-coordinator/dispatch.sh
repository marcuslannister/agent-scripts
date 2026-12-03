#!/usr/bin/env bash
# Start a worker in a new Herdr tab and give it its first prompt, but only when no dialog waits.
# Herdr can report a startup dialog (folder trust, Codex hook review) as idle, so read the screen too.
# Usage: dispatch.sh <agent name> <kind> <prompt> [-- <start args>]
#        dispatch.sh --resend <agent name> <prompt>   (after the user answered a dialog that ate the prompt)
# Exit: 0 the agent works on the prompt (prints the pane id), 2 a dialog waits (prints the screen; prompt
# not sent or not taken), 1 Herdr error or the agent did not start to work, 64 usage.
set -uo pipefail
usage() { echo "usage: dispatch.sh <agent name> <kind> <prompt> [-- <start args>] | --resend <agent name> <prompt>" >&2; exit 64; }
resend=0
[ "${1:-}" = --resend ] && { resend=1; shift; }
interval="${DISPATCH_INTERVAL:-3}"
tries="${DISPATCH_TRIES:-10}"
dialog='Trust this folder|need review|Do you trust|Do you want to proceed'  # keep the same as wait-settled.sh; see screen-strings.md

state() { herdr agent get "$name" 2>/dev/null | jq -r '.result.agent.agent_status // .result.agent_status // "unknown"'; }
blocked_screen() { # exit 2 with the screen when the agent is blocked or shows a dialog; $1 is an extra note
  local st screen
  st=$(state)
  screen=$(herdr pane read "$pane" --source visible 2>/dev/null | rg -v '^\s*$' | tail -n 15)
  if [ "$st" = blocked ] || printf '%s' "$screen" | rg -qi "$dialog"; then
    echo "$name: dialog waits in pane $pane ($st). Ask the user before you answer it:${1:+ $1}"
    printf '%s\n' "$screen"; exit 2
  fi
}

if [ "$resend" = 1 ]; then
  [ $# -eq 2 ] || usage
  name="$1" prompt="$2"
  pane=$(herdr agent get "$name" 2>/dev/null | jq -r '.result.agent.pane_id // empty')
  [ -n "$pane" ] || { echo "$name: no such agent" >&2; exit 1; }
  # The agent can go back to the eaten prompt after the user answers the dialog: a second prompt would duplicate it.
  [ "$(state)" = working ] && { echo "$name: already working, so the prompt was not sent again" >&2; echo "$pane"; exit 0; }
else
  [ $# -ge 3 ] || usage
  name="$1" kind="$2" prompt="$3"; shift 3
  [ "${1:-}" = "--" ] && shift
  pane=$(herdr tab create --workspace "$HERDR_WORKSPACE_ID" --cwd "$PWD" --label "$name" --no-focus \
    | jq -r '.result.root_pane.pane_id // empty')
  [ -n "$pane" ] || { echo "$name: tab create failed" >&2; exit 1; }

  for _ in $(seq "$tries"); do
    out=$(herdr agent start "$name" --kind "$kind" --pane "$pane" -- "$@" 2>&1)
    printf '%s' "$out" | rg -q agent_pane_busy || break  # the shell of a new tab can need some seconds
    sleep "$interval"
  done
  if ! printf '%s' "$out" | rg -q 'agent_started|agent_not_ready|"agent"'; then
    echo "$name: agent start failed: $out" >&2; exit 1
  fi
fi

# Wait until the agent is ready; stop at the first dialog.
for _ in $(seq "$tries"); do
  blocked_screen
  case $(state) in idle|done) break ;; esac  # an agent that finished an earlier turn shows done
  sleep "$interval"
done
blocked_screen

herdr agent prompt "$name" "$prompt" >/dev/null || { echo "$name: prompt failed" >&2; exit 1; }
# A dialog that opens after start can eat the prompt, and the answer of `agent prompt` can show the old state
# (`done`), so wait until the agent works.
for _ in $(seq "$tries"); do
  sleep "$interval"
  # Test working first: an agent that took the prompt can ask for a tool at once, and that is not an eaten prompt.
  [ "$(state)" = working ] && { echo "$pane"; exit 0; }
  blocked_screen "The prompt was sent before this dialog. If the screen shows that the agent took it, answer the dialog and do not resend."
done
echo "$name: the agent did not start to work on the prompt. Read the screen of pane $pane." >&2
exit 1
