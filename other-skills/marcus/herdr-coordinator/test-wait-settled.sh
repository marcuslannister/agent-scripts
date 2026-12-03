#!/usr/bin/env bash
# Self-check for wait-settled.sh with a fake herdr. $STATES is replayed by `agent get`; $SCREENS gives
# `pane read` the screens of the same check (one token per check, see the cases below).
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
tmp="$(mktemp -d)"
trap 'rm -r "$tmp"' EXIT
cat > "$tmp/herdr" <<'EOF'
#!/usr/bin/env bash
# One `agent get` call is one check. The last state and screen repeat; "gone" fails like agent_not_found.
n=$(cat "$TMPD/count" 2>/dev/null || echo 0)
pick() { read -ra l <<< "$1"; echo "${l[$2]:-${l[${#l[@]}-1]}}"; }
case "$1 $2" in
  "agent get")
    echo $((n + 1)) > "$TMPD/count"
    st=$(pick "$STATES" "$n"); [ "$st" = gone ] && exit 1
    pane=w1:p9; [ "$st" = nopane ] && { st=idle; pane=; }  # nopane: idle, and no pane id
    printf '{"result":{"agent":{"agent_status":"%s","pane_id":"%s"}}}\n' "$st" "$pane" ;;
  "pane read")
    # An empty pane id is served too, as if Herdr read some other pane: the script must not ask for it.
    [ "$3" = w1:p9 ] || [ -z "$3" ] || exit 1
    line='RESULT a round=1 commit=none summary=tmp/s.md'
    shell='✻ Worked for 3m 2s · 1 shell still running'
    token=$(pick "$SCREENS" $((n - 1)))
    case "$token $5" in  # $5 is the --source value. These tokens differ between the two sources.
      "O recent-unwrapped") token=S ;;  # an old shell line that left the visible screen
      "O visible") token=_ ;;
      "V recent-unwrapped") token=R ;;  # the result is readable, the visible screen is not
      "V visible") token=F ;;
      "BIG visible") echo '  Do you want to proceed?'  # early match, then more than a pipe holds
        for _ in {1..14}; do printf '%0131072d\n' 0; done; exit 0 ;;
      BIG*) token=_ ;;
    esac
    case $token in
      F) exit 1 ;;
      _) echo '  › Ask anything' ;;
      R) echo "$line" ;;
      B) echo "● $line" ;;
      T) echo "\`$line\`" ;;
      P) echo 'RESULT <agent name> round=<n> commit=<hash|none> summary=<path>' ;;
      Q) echo "The reply must end with $line" ;;
      D) echo '  Do you want to proceed?' ;;
      TL) echo '  ❯ 1. Yes, I trust this folder' ;;  # Claude folder trust: lowercase "trust"
      S) echo "$shell" ;;
      M) echo '✻ Worked for 3m 2s · 1 monitor still running' ;;
      BA) echo '✻ Worked for 3m 2s · 2 background agents still running' ;;
      RD) echo '  Do you trust the new test?'; echo "$line" ;;
      NC) echo 'RESULT a round=1 commit= summary=tmp/s.md' ;;  # empty commit field
      NS) echo 'RESULT a round=1 commit=none' ;;              # no summary field
      ES) echo 'RESULT a round=1 commit=none summary=' ;;     # empty summary field
      WS) printf '⏺ RESULT a round=1 commit=none\n  summary=tmp/s.md\n' ;;   # the TUI wrapped the reply
      WC) printf '• RESULT a round=1\n  commit=none summary=tmp/s.md\n' ;;   # ... in a narrower pane
    esac ;;
esac
EOF
chmod +x "$tmp/herdr"
fail=0
run() { # run <states> <screens> <wait-settled args...>
  local st="$1" sc="$2"; shift 2
  rm -f "$tmp/count"
  PATH="$tmp:$PATH" TMPD="$tmp" STATES="$st" SCREENS="$sc" WAIT_SETTLED_INTERVAL=0 WAIT_SETTLED_IDLE_MIN=0 \
    bash "$here/wait-settled.sh" "$@" 2>/dev/null
}
check() { # check <expected exit> <states> <screens> [round] [timeout min]
  local want="$1" got=0 out
  out=$(run "$2" "$3" a "${4-1}" "${5-1}") || got=$?
  # Exit 0 must also print the matched line.
  [ "$got" = 0 ] && [[ $out != *'RESULT a round=1 commit=none summary=tmp/s.md'* ]] && got="0-without-line"
  if [ "$got" = "$want" ]; then echo "ok   $want <- $2 / $3 (round ${4-1})"
  else echo "FAIL want $want got $got <- $2 / $3 (round ${4-1})"; fail=1; fi
}
check 0 "idle idle"                     "_ R"          # idle, then the result line
check 0 "working"                       "R"            # the line counts in each state
check 3 "working working gone"          "R" 2          # the old line of round 1 does not end round 2
check 3 "working working gone"          "P"            # placeholder text is not a result
check 3 "working working gone"          "Q"            # the line inside a sentence is not a result
check 0 "idle"                          "B"            # bullet before the line
check 0 "idle"                          "T"            # backtick before the line
check 2 "working blocked"               "_"
check 2 "idle"                          "D"            # dialog shown as idle
check 2 "idle"                          "TL"           # the dialog match ignores case
check 3 "working working gone"          "D"            # dialog words while working
check 5 "idle"                          "_"            # long idle, no result
check 5 "done"                          "_"
check 3 "idle working idle gone"        "_"            # working restarts the idle clock
check 3 "idle idle idle idle gone"      "S"            # a running shell restarts the idle clock
check 3 "gone"                          "_"
check 4 "working"                       "_" 1 0        # timeout 0 ends after one check
check 64 "working"                      "_" ""         # empty round
check 64 "working"                      "_" x          # round is not a number
# Round 2 of the review.
check 3 "idle idle idle idle gone"      "M"            # a running monitor restarts the idle clock
check 3 "idle idle idle idle gone"      "BA"           # ... and so do running background agents
check 5 "idle idle gone"                "O"            # an old shell line in scrollback does not
check 0 "idle"                          "RD"           # a result wins over dialog words
check 3 "working working gone"          "NC"           # a result needs a commit value
check 3 "working working gone"          "NS"           # ... a summary field
check 3 "working working gone"          "ES"           # ... and a summary value
check 3 "idle idle idle gone"           "F"            # failed reads: no exit 5
check 3 "idle idle gone"                "V"            # failed visible read: no exit 0
check 3 "nopane nopane nopane gone"     "R"            # empty pane id: no read, no exit 0
check 3 "idle idle idle gone"           "_ F _"        # a failed read stops the idle clock
check 2 "blocked"                       "F"            # blocked needs no pane
check 4 "idle"                          "F" 1 0        # the deadline needs no pane
check 2 "idle gone"                     "BIG"          # a large screen does not hide the dialog
check 3 "working gone"                  "_" 1 08       # 08 is eight, not a bad octal number
check 0 "working gone"                  "R" 01         # round 01 is round 1
check 0 "working gone"                  "WS"           # a wrapped reply is still a result
check 0 "working gone"                  "WC"
usage_check() { # usage_check <label> <wait-settled args...>
  local label="$1" got=0; shift
  run gone _ "$@" >/dev/null || got=$?
  if [ "$got" = 64 ]; then echo "ok   64 <- $label"; else echo "FAIL want 64 got $got <- $label"; fail=1; fi
}
usage_check "no round"          a
usage_check "extra argument"    a 1 1 x
usage_check "empty name"        "" 1
usage_check "name with a space" "a b" 1
usage_check "name with a dot"   "a.*" 1
# The dialog regex is a copy in two scripts. An empty value means that the line was not found.
dialog_of() { rg -o "^dialog='[^']*'" "$here/$1" || true; }
wait_dialog=$(dialog_of wait-settled.sh) dispatch_dialog=$(dialog_of dispatch.sh)
if [ -n "$wait_dialog" ] && [ "$wait_dialog" = "$dispatch_dialog" ]; then echo "ok   dialog regex is the same as in dispatch.sh"
else echo "FAIL dialog regex differs: wait-settled.sh [$wait_dialog] dispatch.sh [$dispatch_dialog]"; fail=1; fi
exit "$fail"
