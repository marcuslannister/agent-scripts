#!/usr/bin/env bash
# Wait until a Herdr agent prints the RESULT line of this round. `idle` is not the end: long tasks
# pause between steps. One poll loop, so nothing scrolls the line out of view.
# Usage: wait-settled.sh <agent name> <round> [timeout minutes, default 480]
# Exit: 0 result (prints the line), 2 blocked or dialog, 3 agent gone, 4 timeout, 5 idle with no result,
# 64 usage.
set -uo pipefail
usage() { echo "usage: wait-settled.sh <agent name> <round> [timeout minutes]" >&2; exit 64; }
[ $# -ge 2 ] && [ $# -le 3 ] && [[ $1 =~ ^[a-z0-9_-]+$ && $2 =~ ^[0-9]+$ && ${3:-480} =~ ^[0-9]+$ ]] || usage
name="$1" round=$((10#$2)) timeout_min=$((10#${3:-480}))  # 10#: a leading zero is not octal
interval="${WAIT_SETTLED_INTERVAL:-45}"
idle_min="${WAIT_SETTLED_IDLE_MIN:-10}"
dialog='Trust this folder|need review|Do you trust|Do you want to proceed'  # keep the same as dispatch.sh; see screen-strings.md
busy='(shells?|monitors?|background agents?) still running'  # see screen-strings.md
# The prefix takes a reply bullet or a backtick, but no words: a prompt that names the line must not match.
result="^[^[:alnum:]]*RESULT $name round=$round commit=[^[:space:]]+ summary=[^[:space:]]+"
# Bash 3.2 (stock macOS) has no %(...)T: fall back to date there.
if printf -v now '%(%s)T' -1 2>/dev/null && [[ $now =~ ^[0-9]+$ ]]; then epoch() { printf -v now '%(%s)T' -1; }
else epoch() { now=$(date +%s); }; fi
epoch
deadline=$(( now + timeout_min * 60 ))
idle_since=
while :; do
  if ! json=$(herdr agent get "$name" 2>/dev/null); then
    echo "$name: gone"; exit 3
  fi
  if [[ $json =~ \"agent_status\":\"([^\"]*)\" ]]; then state="${BASH_REMATCH[1]}"; else state=$(printf '%s' "$json" | jq -r '.result.agent.agent_status // "unknown"'); fi
  if [[ $json =~ \"pane_id\":\"([^\"]*)\" ]]; then pane="${BASH_REMATCH[1]}"; else pane=$(printf '%s' "$json" | jq -r '.result.agent.pane_id // empty'); fi
  [ "$state" = blocked ] && { echo "$name: blocked"; exit 2; }
  calm=0
  case "$state" in idle|done) calm=1 ;; esac
  # A check that cannot read what it needs proves nothing. Idle and done also need the visible screen.
  seen=0 visible= screen=
  if [ -n "$pane" ] && screen=$(herdr pane read "$pane" --source recent-unwrapped --lines 50 2>/dev/null); then
    if [ "$calm" = 0 ] || visible=$(herdr pane read "$pane" --source visible 2>/dev/null); then seen=1; fi
  fi
  # A TUI wraps a long reply itself, and recent-unwrapped does not join those lines: join the fields.
  if [[ $screen == *$'\n '* ]] && [[ $screen == *commit=* || $screen == *summary=* ]]; then
    screen=$(jq -Rrs 'gsub("\n +(?=(commit|summary)=)"; " ")' <<<"${screen:-}")
  fi
  epoch
  if [ "$seen" = 0 ]; then
    idle_since=
  elif [[ $screen == *"RESULT $name round=$round "* ]] && {
    found=
    while IFS= read -r _rl; do [[ $_rl =~ $result ]] && found="$_rl"; done <<<"$screen"
    [ -n "$found" ]
  }; then
    printf '%s\n' "$found"; exit 0
  # Herdr can show a dialog as idle. Read the visible screen only: scrollback keeps answered dialogs.
  # No `rg -q` at the end of a pipeline: with pipefail, its early exit can hide the match.
  elif [ "$calm" = 1 ] && {
    # Fast check: take last 15 non-blank lines via pure bash, match dialog case-insensitively.
    _nl=(); while IFS= read -r _l; do [[ $_l =~ [^[:space:]] ]] && _nl+=("$_l"); done <<<"$visible"
    _tail=""; _start=$(( ${#_nl[@]} > 15 ? ${#_nl[@]} - 15 : 0 ))
    for ((_i=_start; _i<${#_nl[@]}; _i++)); do _tail+="${_nl[_i]}"$'\n'; done
    shopt -s nocasematch; [[ $_tail =~ $dialog ]]; _dm=$?; shopt -u nocasematch
    [ "$_dm" -eq 0 ]
  }; then
    echo "$name: dialog on screen ($state)"; exit 2
  elif [ "$state" = working ] || [[ $visible =~ $busy ]]; then
    idle_since=
  elif [ "$calm" = 1 ]; then
    if [ -z "$idle_since" ]; then
      idle_since=$now
    elif [ $(( now - idle_since )) -ge $(( idle_min * 60 )) ]; then
      echo "$name: $state, no result"; exit 5
    fi
  fi
  if [ "$now" -ge "$deadline" ]; then echo "$name: timeout ($state)"; exit 4; fi
  [ "$interval" = 0 ] || sleep "$interval"
done
