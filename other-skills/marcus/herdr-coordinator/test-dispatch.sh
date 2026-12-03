#!/usr/bin/env bash
# Self-check for dispatch.sh with a fake herdr. $STATES is replayed by `agent get`; $SCREENS by `pane read`
# ("_" is a blank screen, "D" a dialog, "L" a dialog in lowercase). `agent prompt` is logged to $tmp/prompted.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
tmp="$(mktemp -d)"
trap 'rm -r "$tmp"' EXIT
cat > "$tmp/herdr" <<'EOF'
#!/usr/bin/env bash
next() { local f="$TMPD/$1" n; n=$(cat "$f" 2>/dev/null || echo 0); echo $((n + 1)) > "$f"
  read -ra s <<< "$2"; echo "${s[$n]:-${s[${#s[@]}-1]}}"; }
case "$1 $2" in
  "tab create") echo created >> "$TMPD/created"; echo '{"result":{"root_pane":{"pane_id":"w1:p9"}}}' ;;
  "agent start") echo '{"result":{"agent":{"agent_status":"idle"}},"type":"agent_started"}' ;;
  "agent get") st=$(next st "$STATES"); [ "$st" = gone ] && { echo '{}'; exit 0; }; printf '{"result":{"agent":{"agent_status":"%s","pane_id":"w1:p9"}}}\n' "$st" ;;
  "pane read") case $(next sc "$SCREENS") in
    D) echo "  Trust this folder?" ;; L) echo "  ❯ 1. Yes, I trust this folder" ;; *) echo "  › Ask anything" ;; esac ;;
  "agent prompt") echo sent >> "$TMPD/prompted" ;;
esac
EOF
chmod +x "$tmp/herdr"
fail=0
check() { # check <expected exit> <expected prompts> <states> <screens> [resend]
  local want="$1" wantp="$2" got=0 p args=(a claude "do it")
  [ "${5:-}" = resend ] && args=(--resend a "do it")
  rm -f "$tmp/st" "$tmp/sc" "$tmp/prompted" "$tmp/created"
  PATH="$tmp:$PATH" TMPD="$tmp" STATES="$3" SCREENS="$4" HERDR_WORKSPACE_ID=w1 DISPATCH_INTERVAL=0 \
    bash "$here/dispatch.sh" "${args[@]}" >/dev/null 2>&1 || got=$?
  p=0; [ -f "$tmp/prompted" ] && p=$(($(wc -l < "$tmp/prompted")))
  [ "${5:-}" = resend ] && [ -f "$tmp/created" ] && got="tab-created"  # resend must reuse the agent's pane
  if [ "$got" = "$want" ] && [ "$p" = "$wantp" ]; then echo "ok   exit $want, $p prompt <- $3 / $4"
  else echo "FAIL want exit $want/$wantp prompt, got $got/$p <- $3 / $4"; fail=1; fi
}
# State reads in order: ready loop (blocked_screen, ready test), blocked_screen before the prompt, then after the prompt
# (working test, blocked_screen) for each pass. The last state repeats.
check 0 1 "idle idle idle working"                 "_"       # clean start: prompt sent, agent works
check 0 1 "unknown unknown idle idle idle working" "_"       # waits until ready
check 2 0 "blocked"                                "D"       # blocked at start: no prompt
check 2 0 "idle"                                   "D"       # dialog shown as idle: no prompt
check 2 0 "idle"                                   "L"       # the dialog match ignores case: no prompt
check 2 1 "idle"                                   "_ _ D"   # dialog after the prompt: reported
check 2 1 "idle idle idle blocked"                 "_"       # took the prompt, then asks for a tool at once: exit 2, no resend
check 0 1 "idle idle idle working blocked"         "_"       # works, then asks for a tool: success, not a dialog
check 1 1 "idle"                                   "_"       # prompt not taken, no dialog: exit 1
check 0 1 "idle idle idle done done working"       "_"       # old `done` after the prompt: waits for working
check 1 1 "idle idle idle done"                    "_"       # only an old `done`: not taken, exit 1
check 0 1 "idle idle idle idle working"            "_" resend  # resend: reuses the pane, prompt sent, agent works
check 0 0 "idle working"                           "_" resend  # resend while already working: no second prompt
check 2 0 "idle idle"                              "D" resend  # resend while the dialog still waits: no prompt
check 1 0 "gone"                                   "_" resend  # resend to a missing agent: exit 1
exit "$fail"
