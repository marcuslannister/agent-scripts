#!/usr/bin/env bash
# Start a worker in a new Herdr tab and give it its first prompt, but only when no dialog waits.
# Herdr can report a startup dialog (folder trust, Codex hook review) as idle, so read the screen too.
# Usage: dispatch.sh <agent name> <kind> <prompt> [-- <start args>]
# Exit: 0 prompt sent (prints the pane id), 2 a dialog waits (prints the screen; prompt not sent
# or not taken), 1 Herdr error, 64 usage.
set -uo pipefail
[ $# -ge 3 ] || { echo "usage: dispatch.sh <agent name> <kind> <prompt> [-- <start args>]" >&2; exit 64; }
name="$1" kind="$2" prompt="$3"; shift 3
[ "${1:-}" = "--" ] && shift
interval="${DISPATCH_INTERVAL:-3}"
tries="${DISPATCH_TRIES:-10}"
dialog='Trust this folder|need review|Do you trust|Do you want to proceed'

state() { herdr agent get "$name" 2>/dev/null | jq -r '.result.agent.agent_status // .result.agent_status // "unknown"'; }
blocked_screen() { # exit 2 with the screen when the agent is blocked or shows a dialog
  local st screen
  st=$(state)
  screen=$(herdr pane read "$pane" --source visible 2>/dev/null | rg -v '^\s*$' | tail -n 15)
  if [ "$st" = blocked ] || printf '%s' "$screen" | rg -q "$dialog"; then
    echo "$name: dialog waits in pane $pane ($st). Ask the user before you answer it:"
    printf '%s\n' "$screen"; exit 2
  fi
}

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

# Wait until the agent is ready; stop at the first dialog.
for _ in $(seq "$tries"); do
  blocked_screen
  [ "$(state)" = idle ] && break
  sleep "$interval"
done
blocked_screen

herdr agent prompt "$name" "$prompt" >/dev/null || { echo "$name: prompt failed" >&2; exit 1; }
# A dialog that opens after start can eat the prompt: the agent then stays idle.
sleep "$interval"
blocked_screen
echo "$pane"
