#!/usr/bin/env bash
# Self-check for dispatch.sh with an exported fake herdr function (avoids per-call exec overhead).
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
unset DISPATCH_INTERVAL DISPATCH_TRIES  # test the real defaults

herdr() {
  next() { local f="$TMPD/$1" n=0 s; [ -f "$f" ] && read -r n < "$f" || true; echo $((n + 1)) > "$f"
    read -ra s <<< "$2"; printf '%s\n' "${s[$n]:-${s[${#s[@]}-1]}}"; }
  case "$1 $2" in
    "tab create") echo created >> "$TMPD/created"; echo '{"result":{"root_pane":{"pane_id":"w1:p9"}}}' ;;
    "agent start") echo '{"result":{"agent":{"agent_status":"idle"}},"type":"agent_started"}' ;;
    "agent get") local st; st=$(next st "$STATES"); [ "$st" = gone ] && { echo '{}'; return 0; }; printf '{"result":{"agent":{"agent_status":"%s","pane_id":"w1:p9"}}}\n' "$st" ;;
    "pane read") case $(next sc "$SCREENS") in
      D) echo "  Trust this folder?" ;; P) [ -f "$TMPD/prompted" ] && echo "  Trust this folder?" || echo "  › Ask anything" ;; L) echo "  ❯ 1. Yes, I trust this folder" ;; *) echo "  › Ask anything" ;; esac ;;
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
  local cid=$case_id want="$1" wantp="$2" st="$3" sc="$4" resend="${5:-}" wants="${6:-}"
  (
    local cdir="$tmp/c-$cid" got=0 p=0 slept=0 args=(a claude "do it")
    mkdir -p "$cdir"
    [ "$resend" = resend ] && args=(--resend a "do it")
    ( set -- "${args[@]}"; sleep() { echo "$1" >> "$TMPD/slept"; }
      TMPD="$cdir" STATES="$st" SCREENS="$sc" HERDR_WORKSPACE_ID=w1 source "$here/dispatch.sh" ) >/dev/null 2>&1 || got=$?
    if [ -f "$cdir/prompted" ]; then while IFS= read -r _; do p=$((p + 1)); done < "$cdir/prompted"; fi
    [ "$resend" = resend ] && [ -f "$cdir/created" ] && got="tab-created"
    if [ -f "$cdir/slept" ]; then while IFS= read -r d; do [ "$d" = 1 ] && slept=$((slept + 1)) || slept="bad-duration-$d"; done < "$cdir/slept"; fi
    if [ "$got" = "$want" ] && [ "$p" = "$wantp" ] && [ "${wants:-$slept}" = "$slept" ]; then echo "ok   exit $want, $p prompt, $slept sleeps <- $st / $sc" > "$cdir/msg"
    else echo "FAIL want exit $want/$wantp prompt/${wants:-any} sleeps, got $got/$p/$slept <- $st / $sc" > "$cdir/msg"; exit 1; fi
  ) &
  pids+=($!)
  if [ "$batch" -ge 5 ]; then flush_batch; fi
}
check 0 1 "idle working"                           "_" "" 0
check 0 1 "idle idle working"                      "_"
check 0 1 "unknown idle working"                   "_"
check 2 0 "blocked"                                "D"
check 2 0 "idle"                                   "D"
check 2 0 "idle"                                   "L"
check 2 1 "idle"                                   "_ D"
check 2 1 "idle"                                   "_ _ D"
check 2 1 "idle blocked"                           "_"
check 0 1 "idle working blocked"                   "_"
check 1 1 "idle"                                   "_" "" 30
check 0 1 "done done working"                      "_"
check 1 1 "idle done"                              "_"
check 0 1 "idle idle idle working"                 "_" resend
check 0 0 "idle working"                           "_" resend
check 2 0 "idle idle"                              "D" resend
check 1 0 "gone"                                   "_" resend
idles=$(printf 'idle %.0s' {1..31})
check 0 1 "${idles}working"                        "_" "" 30     # working on check 31, after the last sleep
check 1 0 "unknown"                                "_" "" 30     # never ready: no prompt
check 0 0 "idle idle working"                      "_" resend 0  # work resumes while waiting: no second prompt
check 2 1 "idle"                                   "P"           # dialog only after the prompt is sent
check 0 0 "idle idle working"                      "D" resend 0  # work resumes with old dialog text on screen
flush_batch
for ((i=1; i<=case_id; i++)); do [ -f "$tmp/c-$i/msg" ] && cat "$tmp/c-$i/msg"; done
exit "$fail"
