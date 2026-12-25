#!/usr/bin/env bash
# Self-check for setup-jev.sh. Temporary HOME and stub tools: no real file or service changes.
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/bin" "$tmp/repo/global/bin"
cp "$here/setup-jev.sh" "$tmp/repo/global/bin/"

stub() { printf '#!/usr/bin/env bash\n%s\n' "$2" >"$tmp/bin/$1" && chmod +x "$tmp/bin/$1"; }
for tool in codex claude pi opencode zsh npx security pbcopy setx; do
  stub "$tool" "echo \"$tool \$*\" >>\"$tmp/calls\""
done
# shellcheck disable=SC2016 # the stub expands these
stub uname 'echo "$FAKE_OS"'
# shellcheck disable=SC2016
stub pbpaste 'printf "%s" "${CLIP:-}"'

run() { # system, home
  : >"$tmp/calls"
  env -u TYPESAFE_API_KEY HOME="$2" USER=tester FAKE_OS="$1" PATH="$tmp/bin:$PATH" \
    bash "$tmp/repo/global/bin/setup-jev.sh" </dev/null >"$tmp/out" 2>&1
}
fail() { echo "FAIL: $*"; cat "$tmp/out" "$tmp/calls"; exit 1; }

# Linux: no key and no terminal stops before any change.
home=$tmp/linux
mkdir -p "$home/.config/opencode" "$home/.config/jev"
run Linux "$home" && fail "ran without a key"
[ ! -e "$home/.zprofile" ] || fail "changed .zprofile without a key"

echo -n oc_test_key >"$home/.config/jev/key"
echo '{"theme":"x"}' >"$home/.config/opencode/opencode.json"
run Linux "$home" || fail "linux run"
run Linux "$home" || fail "second linux run"
[ "$(grep -c '>>> jev-zen >>>' "$home/.zprofile")" = 1 ] || fail "block not added exactly once"
jq -e '.theme == "x" and .mcp.jev.command[1] == "-lc"' "$home/.config/opencode/opencode.json" >/dev/null || fail "opencode.json"
grep -q 'codex mcp add jev -- .*zsh -lc exec npx' "$tmp/calls" || fail "codex entry"
if grep -rq oc_test_key "$tmp/calls" "$home/.zprofile" "$home/.config/opencode"; then fail "key leaked into a config"; fi

# macOS: a key on the clipboard goes to the Keychain, and the clipboard is cleared.
mkdir -p "$tmp/mac"
CLIP=oc_clip_key run Darwin "$tmp/mac" || fail "mac run"
grep -q 'security add-generic-password .*oc_clip_key' "$tmp/calls" || fail "keychain"
grep -q pbcopy "$tmp/calls" || fail "clipboard not cleared"

# Windows: the key goes to the user environment and the Codex entry.
mkdir -p "$tmp/win"
: >"$tmp/calls"
TYPESAFE_API_KEY=oc_win_key HOME="$tmp/win" FAKE_OS=MINGW64_NT PATH="$tmp/bin:$PATH" \
  bash "$tmp/repo/global/bin/setup-jev.sh" </dev/null >"$tmp/out" 2>&1 || fail "windows run"
grep -q 'setx TYPESAFE_API_KEY oc_win_key' "$tmp/calls" || fail "setx"
grep -q 'codex mcp add jev --env TYPESAFE_API_KEY=oc_win_key .* -- cmd /c npx' "$tmp/calls" || fail "windows codex entry"
echo ok
