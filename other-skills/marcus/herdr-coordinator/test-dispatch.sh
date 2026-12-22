#!/usr/bin/env bash
# Self-check for dispatch.sh with an exported fake herdr function (avoids per-call exec overhead).
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

herdr() {
  next() { local f="$TMPD/$1" n=0 s; [ -f "$f" ] && read -r n < "$f" || true; echo $((n + 1)) > "$f"
    read -ra s <<< "$2"; printf '%s\n' "${s[$n]:-${s[${#s[@]}-1]}}"; }
  case "$1 $2" in
    "tab create") echo created >> "$TMPD/created"; echo '{"result":{"root_pane":{"pane_id":"w1:p9"}}}' ;;
    "agent start") echo '{"result":{"agent":{"agent_status":"idle"}},"type":"agent_started"}' ;;
    "agent get") local st; st=$(next st "$STATES"); [ "$st" = gone ] && { echo '{}'; return 0; }; printf '{"result":{"agent":{"agent_status":"%s","pane_id":"w1:p9"}}}\n' "$st" ;;
    "pane read") case $(next sc "$SCREENS") in
      D) echo "  Trust this folder?" ;; L) echo "  ❯ 1. Yes, I trust this folder" ;; *) echo "  › Ask anything" ;; esac ;;
    "agent prompt") echo sent >> "$TMPD/prompted" ;;
  esac
}
export -f herdr

fail=0 case_id=0 batch=0 pids=()
flush_batch() {
  for p in ${pids[@]+"${pids[@]}"}; do  # Bash 3.2: an empty "${a[@]}" trips set -u
  wait "$p" || fail=1; done
  pids=(); batch=0
}
check() {
  case_id=$((case_id + 1)); batch=$((batch + 1))
  local cid=$case_id want="$1" wantp="$2" st="$3" sc="$4" resend="${5:-}"
  (
    local cdir="$tmp/c-$cid" got=0 p=0 args=(a claude "do it")
    mkdir -p "$cdir"
    [ "$resend" = resend ] && args=(--resend a "do it")
    ( set -- "${args[@]}"; TMPD="$cdir" STATES="$st" SCREENS="$sc" HERDR_WORKSPACE_ID=w1 DISPATCH_INTERVAL=0 source "$here/dispatch.sh" ) >/dev/null 2>&1 || got=$?
    if [ -f "$cdir/prompted" ]; then while IFS= read -r _; do p=$((p + 1)); done < "$cdir/prompted"; fi
    [ "$resend" = resend ] && [ -f "$cdir/created" ] && got="tab-created"
    if [ "$got" = "$want" ] && [ "$p" = "$wantp" ]; then echo "ok   exit $want, $p prompt <- $st / $sc" > "$cdir/msg"
    else echo "FAIL want exit $want/$wantp prompt, got $got/$p <- $st / $sc" > "$cdir/msg"; exit 1; fi
  ) &
  pids+=($!)
  if [ "$batch" -ge 5 ]; then flush_batch; fi
}
check 0 1 "idle idle idle working"                 "_"
check 0 1 "unknown unknown idle idle idle working" "_"
check 2 0 "blocked"                                "D"
check 2 0 "idle"                                   "D"
check 2 0 "idle"                                   "L"
check 2 1 "idle"                                   "_ _ D"
check 2 1 "idle idle idle blocked"                 "_"
check 0 1 "idle idle idle working blocked"         "_"
check 1 1 "idle"                                   "_"
check 0 1 "idle idle idle done done working"       "_"
check 1 1 "idle idle idle done"                    "_"
check 0 1 "idle idle idle idle working"            "_" resend
check 0 0 "idle working"                           "_" resend
check 2 0 "idle idle"                              "D" resend
check 1 0 "gone"                                   "_" resend
flush_batch
for ((i=1; i<=case_id; i++)); do [ -f "$tmp/c-$i/msg" ] && cat "$tmp/c-$i/msg"; done
exit "$fail"
