#!/usr/bin/env bash
# Self-check for wait-settled.sh with an exported fake herdr function (avoids per-call exec overhead).
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

herdr() {
  local n=0 st pane line shell token
  [ -f "$TMPD/count" ] && read -r n < "$TMPD/count" || true
  pick() { local l; read -ra l <<< "$1"; printf '%s\n' "${l[$2]:-${l[${#l[@]}-1]}}"; }
  case "$1 $2" in
    "agent get")
      echo $((n + 1)) > "$TMPD/count"
      st=$(pick "$STATES" "$n"); [ "$st" = gone ] && return 1
      pane=w1:p9; [ "$st" = nopane ] && { st=idle; pane=; }
      printf '{"result":{"agent":{"agent_status":"%s","pane_id":"%s"}}}\n' "$st" "$pane" ;;
    "pane read")
      [ "$3" = w1:p9 ] || [ -z "$3" ] || return 1
      line='RESULT a round=1 commit=none summary=tmp/s.md'
      shell='✻ Worked for 3m 2s · 1 shell still running'
      token=$(pick "$SCREENS" $((n - 1)))
      case "$token $5" in
        "O recent-unwrapped") token=S ;;
        "O visible") token=_ ;;
        "V recent-unwrapped") token=R ;;
        "V visible") token=F ;;
        "BIG visible") echo '  Do you want to proceed?'
          for _ in {1..14}; do printf '%0131072d\n' 0; done; return 0 ;;
        BIG*) token=_ ;;
      esac
      case $token in
        F) return 1 ;;
        _) echo '  › Ask anything' ;;
        R) echo "$line" ;;
        B) echo "● $line" ;;
        T) echo "\`$line\`" ;;
        P) echo 'RESULT <agent name> round=<n> commit=<hash|none> summary=<path>' ;;
        Q) echo "The reply must end with $line" ;;
        D) echo '  Do you want to proceed?' ;;
        TL) echo '  ❯ 1. Yes, I trust this folder' ;;
        S) echo "$shell" ;;
        M) echo '✻ Worked for 3m 2s · 1 monitor still running' ;;
        BA) echo '✻ Worked for 3m 2s · 2 background agents still running' ;;
        RD) echo '  Do you trust the new test?'; echo "$line" ;;
        NC) echo 'RESULT a round=1 commit= summary=tmp/s.md' ;;
        NS) echo 'RESULT a round=1 commit=none' ;;
        ES) echo 'RESULT a round=1 commit=none summary=' ;;
        WS) printf '⏺ RESULT a round=1 commit=none\n  summary=tmp/s.md\n' ;;
        WC) printf '• RESULT a round=1\n  commit=none summary=tmp/s.md\n' ;;
      esac ;;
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
  local cid=$case_id want="$1" st="$2" sc="$3" rnd="${4-1}" tmo="${5-1}"
  (
    local cdir="$tmp/c-$cid" got=0 out
    mkdir -p "$cdir"
    out=$( ( set -- a "$rnd" "$tmo"; TMPD="$cdir" STATES="$st" SCREENS="$sc" WAIT_SETTLED_INTERVAL=0 WAIT_SETTLED_IDLE_MIN=0 source "$here/wait-settled.sh" ) 2>/dev/null ) || got=$?
    [ "$got" = 0 ] && [[ $out != *'RESULT a round=1 commit=none summary=tmp/s.md'* ]] && got="0-without-line"
    if [ "$got" = "$want" ]; then echo "ok   $want <- $st / $sc (round $rnd)" > "$cdir/msg"
    else echo "FAIL want $want got $got <- $st / $sc (round $rnd)" > "$cdir/msg"; exit 1; fi
  ) &
  pids+=($!)
  if [ "$batch" -ge 6 ]; then flush_batch; fi
}
check 0 "idle idle"                     "_ R"
check 0 "working"                       "R"
check 3 "working working gone"          "R" 2
check 3 "working working gone"          "P"
check 3 "working working gone"          "Q"
check 0 "idle"                          "B"
check 0 "idle"                          "T"
check 2 "working blocked"               "_"
check 2 "idle"                          "D"
check 2 "idle"                          "TL"
check 3 "working working gone"          "D"
check 5 "idle"                          "_"
check 5 "done"                          "_"
check 3 "idle working idle gone"        "_"
check 3 "idle idle idle idle gone"      "S"
check 3 "gone"                          "_"
check 4 "working"                       "_" 1 0
check 64 "working"                      "_" ""
check 64 "working"                      "_" x
check 3 "idle idle idle idle gone"      "M"
check 3 "idle idle idle idle gone"      "BA"
check 5 "idle idle gone"                "O"
check 0 "idle"                          "RD"
check 3 "working working gone"          "NC"
check 3 "working working gone"          "NS"
check 3 "working working gone"          "ES"
check 3 "idle idle idle gone"           "F"
check 3 "idle idle gone"                "V"
check 3 "nopane nopane nopane gone"     "R"
check 3 "idle idle idle gone"           "_ F _"
check 2 "blocked"                       "F"
check 4 "idle"                          "F" 1 0
check 2 "idle gone"                     "BIG"
check 3 "working gone"                  "_" 1 08
check 0 "working gone"                  "R" 01
check 0 "working gone"                  "WS"
check 0 "working gone"                  "WC"
usage_check() {
  case_id=$((case_id + 1)); batch=$((batch + 1))
  local cid=$case_id label="$1"; shift
  (
    local cdir="$tmp/c-$cid" got=0
    mkdir -p "$cdir"
    TMPD="$cdir" STATES=gone SCREENS=_ WAIT_SETTLED_INTERVAL=0 WAIT_SETTLED_IDLE_MIN=0 \
      bash "$here/wait-settled.sh" "$@" >/dev/null 2>&1 || got=$?
    if [ "$got" = 64 ]; then echo "ok   64 <- $label" > "$cdir/msg"
    else echo "FAIL want 64 got $got <- $label" > "$cdir/msg"; exit 1; fi
  ) &
  pids+=($!)
  if [ "$batch" -ge 6 ]; then flush_batch; fi
}
usage_check "no round"          a
usage_check "extra argument"    a 1 1 x
usage_check "empty name"        "" 1
usage_check "name with a space" "a b" 1
usage_check "name with a dot"   "a.*" 1
flush_batch
# Stock macOS Bash 3.2 must run the script as is; a PATH stub hands each call to the exported herdr.
if [ -x /bin/bash ]; then
  mkdir -p "$tmp/bin" "$tmp/stock"; printf '#!/usr/bin/env bash\nherdr "$@"\n' > "$tmp/bin/herdr"; chmod +x "$tmp/bin/herdr"
  for want in 0 4; do
    got=0; sc=R; [ "$want" = 4 ] && sc=_
    out=$(PATH="$tmp/bin:$PATH" TMPD="$tmp/stock" STATES=working SCREENS=$sc WAIT_SETTLED_INTERVAL=0 \
      /bin/bash "$here/wait-settled.sh" a 1 0 2>&1) || got=$?
    rm -f "$tmp/stock/count"
    if [ "$got" = "$want" ] && [[ $want != 0 || $out == *'RESULT a round=1 commit=none summary=tmp/s.md'* ]]; then echo "ok   $want <- /bin/bash $(/bin/bash -c 'echo $BASH_VERSION')"
    else echo "FAIL want $want got $got <- /bin/bash: $out"; fail=1; fi
  done
fi
for ((i=1; i<=case_id; i++)); do [ -f "$tmp/c-$i/msg" ] && cat "$tmp/c-$i/msg"; done
dialog_of() { grep -o "^dialog='[^']*'" "$here/$1" || true; }
wait_dialog=$(dialog_of wait-settled.sh) dispatch_dialog=$(dialog_of dispatch.sh)
if [ -n "$wait_dialog" ] && [ "$wait_dialog" = "$dispatch_dialog" ]; then echo "ok   dialog regex is the same as in dispatch.sh"
else echo "FAIL dialog regex differs: wait-settled.sh [$wait_dialog] dispatch.sh [$dispatch_dialog]"; fail=1; fi
exit "$fail"
