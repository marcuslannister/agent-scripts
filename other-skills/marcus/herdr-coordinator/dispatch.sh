#!/usr/bin/env bash
# Start a worker in a new Herdr tab and give it its first prompt, but only when no dialog waits.
# Herdr can report a startup dialog (folder trust, Codex hook review) as idle, so read the screen too.
# Usage: dispatch.sh <agent name> <kind> <prompt> [-- <start args>]
#        dispatch.sh --resend <agent name> <prompt>   (after the user answered a dialog that ate the prompt)
# Exit: 0 the agent works on the prompt (prints the pane id), 2 a dialog waits (prints the screen; prompt
# not sent or not taken), 1 Herdr error or the agent did not become ready or start to work, 64 usage.
set -uo pipefail
usage() { echo "usage: dispatch.sh <agent name> <kind> <prompt> [-- <start args>] | --resend <agent name> <prompt>" >&2; exit 64; }
resend=0
[ "${1:-}" = --resend ] && { resend=1; shift; }
interval="${DISPATCH_INTERVAL:-1}"
tries="${DISPATCH_TRIES:-30}"
dialog='Trust this folder|need review|Do you trust|Do you want to proceed'  # keep the same as wait-settled.sh; see screen-strings.md

state() {
  local j; j=$(herdr agent get "$name" 2>/dev/null)
  if [[ $j =~ \"agent_status\":\"([^\"]*)\" ]]; then printf '%s\n' "${BASH_REMATCH[1]}"
  else printf '%s' "$j" | jq -r '.result.agent.agent_status // .result.agent_status // "unknown"'; fi
}
blocked_screen() { # exit 2 with the screen when the agent is blocked or shows a dialog; $1 is an extra note, $2 optional state
  local st raw _l _start _i screen="" _dm
  local _nl=()
  st="${2:-$(state)}"
  raw=$(herdr pane read "$pane" --source visible 2>/dev/null || true)
  while IFS= read -r _l; do [[ $_l =~ [^[:space:]] ]] && _nl+=("$_l"); done <<<"$raw"
  _start=$(( ${#_nl[@]} > 15 ? ${#_nl[@]} - 15 : 0 ))
  for ((_i=_start; _i<${#_nl[@]}; _i++)); do screen+="${_nl[_i]}"$'\n'; done
  shopt -s nocasematch; [[ $screen =~ $dialog ]]; _dm=$?; shopt -u nocasematch
  if [ "$st" = blocked ] || [ "$_dm" -eq 0 ]; then
    echo "$name: dialog waits in pane $pane ($st). Ask the user before you answer it:${1:+ $1}"
    printf '%s' "$screen"; exit 2
  fi
}

if [ "$resend" = 1 ]; then
  [ $# -eq 2 ] || usage
  name="$1" prompt="$2"
  j=$(herdr agent get "$name" 2>/dev/null)
  if [[ $j =~ \"pane_id\":\"([^\"]*)\" ]]; then pane="${BASH_REMATCH[1]}"; else pane=$(printf '%s' "$j" | jq -r '.result.agent.pane_id // empty'); fi
  [ -n "$pane" ] || { echo "$name: no such agent" >&2; exit 1; }
  # The agent can go back to the eaten prompt after the user answers the dialog: a second prompt would duplicate it.
  [ "$(state)" = working ] && { echo "$name: already working, so the prompt was not sent again" >&2; echo "$pane"; exit 0; }
else
  [ $# -ge 3 ] || usage
  name="$1" kind="$2" prompt="$3"; shift 3
  [ "${1:-}" = "--" ] && shift
  j=$(herdr tab create --workspace "$HERDR_WORKSPACE_ID" --cwd "$PWD" --label "$name" --no-focus)
  if [[ $j =~ \"pane_id\":\"([^\"]*)\" ]]; then pane="${BASH_REMATCH[1]}"; else pane=$(printf '%s' "$j" | jq -r '.result.root_pane.pane_id // empty'); fi
  [ -n "$pane" ] || { echo "$name: tab create failed" >&2; exit 1; }

  for (( _t=1; _t<=tries; _t++ )); do
    out=$(herdr agent start "$name" --kind "$kind" --pane "$pane" -- "$@" 2>&1)
    [[ $out == *agent_pane_busy* ]] || break  # the shell of a new tab can need some seconds
    if [ "$_t" -lt "$tries" ] && [ "$interval" != 0 ]; then sleep "$interval"; fi
  done
  if ! [[ $out =~ agent_started|agent_not_ready|\"agent\" ]]; then
    echo "$name: agent start failed: $out" >&2; exit 1
  fi
fi

# Wait until the agent is ready; stop at the first dialog. Check, then sleep, so the last check follows `tries` sleeps.
ready=0
for (( _t=0; _t<=tries; _t++ )); do
  st=$(state)
  # Before the screen read: old dialog text can stay visible after the agent resumes.
  if [ "$resend" = 1 ] && [ "$st" = working ]; then
    echo "$name: already working, so the prompt was not sent again" >&2; echo "$pane"; exit 0
  fi
  blocked_screen "" "$st"
  case "$st" in idle|done) ready=1; break ;; esac  # an agent that finished an earlier turn shows done
  if [ "$_t" -lt "$tries" ] && [ "$interval" != 0 ]; then sleep "$interval"; fi
done
[ "$ready" = 1 ] || { echo "$name: the agent did not become ready ($st), so the prompt was not sent. Read the screen of pane $pane." >&2; exit 1; }

herdr agent prompt "$name" "$prompt" >/dev/null || { echo "$name: prompt failed" >&2; exit 1; }
# A dialog that opens after start can eat the prompt, and the answer of `agent prompt` can show the old state
# (`done`), so wait until the agent works.
for (( _t=0; _t<=tries; _t++ )); do
  # Test working first: an agent that took the prompt can ask for a tool at once, and that is not an eaten prompt.
  st=$(state)
  [ "$st" = working ] && { echo "$pane"; exit 0; }
  blocked_screen "The prompt was sent before this dialog. If the screen shows that the agent took it, answer the dialog and do not resend." "$st"
  if [ "$_t" -lt "$tries" ] && [ "$interval" != 0 ]; then sleep "$interval"; fi
done
echo "$name: the agent did not start to work on the prompt. Read the screen of pane $pane." >&2
exit 1
