#!/usr/bin/env bash
# Set up jev-code with OpenCode Zen on this machine. Safe to run again.
# macOS keeps the key in the Keychain and Linux in ~/.config/jev/key (mode 600); MCP servers
# start through a zsh login shell, so no agent config holds the key.
# Windows has no zsh: the key goes into the user environment and into the Codex MCP entry.
# To replace the key: copy it first (macOS), or delete the stored one and run again.
set -euo pipefail

pkg=@french-castle/jev-code@0.5.1
url=https://opencode.ai/inference/systemone
model=jev-1.13-free
repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
keyfile=$HOME/.config/jev/key

info() { printf '==> %s\n' "$*"; }
die() { printf '!!! %s\n' "$*" >&2; exit 1; }
have() { command -v "$1" >/dev/null 2>&1; }

case $(uname -s) in
  Darwin) os=mac ;;
  Linux) os=linux ;;
  MINGW* | MSYS*) os=windows ;;
  *) die "unsupported system: $(uname -s)" ;;
esac
have npx || die "Node.js (npx) is required"
[ "$os" = windows ] || have zsh || die "zsh is required"
[ "$os" = windows ] || ! have opencode || have jq || die "jq is required"

# 1. The key.
stored() {
  case $os in
    mac) security find-generic-password -s jev-zen -w 2>/dev/null ;;
    linux) cat "$keyfile" 2>/dev/null ;;
    windows) printf '%s' "${TYPESAFE_API_KEY:-}" ;;
  esac
}
key='' from_clipboard=0
if [ "$os" = mac ]; then
  clip=$(pbpaste | tr -d '[:space:]')
  case $clip in oc_*) key=$clip from_clipboard=1 ;; esac
fi
[ -n "$key" ] || key=$(stored || true)
if [ -z "$key" ] && [ -t 0 ]; then
  read -rsp 'Paste your OpenCode Zen API key: ' key
  printf '\n'
fi
case $key in oc_*) ;; *) die "no OpenCode Zen key: copy it (macOS) or run this in a terminal and paste it" ;; esac

case $os in
  mac)
    security add-generic-password -U -a "$USER" -s jev-zen -w "$key" \
      || die "cannot write the Keychain; run this in a local terminal, not over SSH"
    [ "$from_clipboard" = 0 ] || pbcopy </dev/null
    ;;
  linux)
    (umask 077 && mkdir -p "$(dirname "$keyfile")" && printf '%s' "$key" >"$keyfile")
    chmod 600 "$keyfile"
    ;;
  windows)
    setx TYPESAFE_API_KEY "$key" >/dev/null
    setx TYPESAFE_BASE_URL "$url" >/dev/null
    setx TYPESAFE_DEFAULT_MODEL "$model" >/dev/null
    export TYPESAFE_API_KEY=$key TYPESAFE_BASE_URL=$url TYPESAFE_DEFAULT_MODEL=$model
    ;;
esac
info "stored the key"

# 2. Shell exports.
if [ "$os" != windows ] && ! grep -q '>>> jev-zen >>>' "$HOME/.zprofile" 2>/dev/null; then
  cat >>"$HOME/.zprofile" <<RC

# >>> jev-zen >>>
export TYPESAFE_API_KEY="\$(security find-generic-password -s jev-zen -w 2>/dev/null || cat "\$HOME/.config/jev/key" 2>/dev/null)"
export TYPESAFE_BASE_URL=$url
export TYPESAFE_DEFAULT_MODEL=$model
# <<< jev-zen <<<
RC
  info "added the jev-zen block to ~/.zprofile"
fi

# 3. Agents. Do not use 'jev-code setup': its unmarked skill copies block the skill sync.
[ "$os" = windows ] || server=("$(command -v zsh)" -lc "exec npx -y $pkg mcp")

if have codex; then
  codex mcp remove jev >/dev/null 2>&1 || true
  if [ "$os" = windows ]; then
    # MSYS_NO_PATHCONV stops Git Bash from turning /c into a path.
    MSYS_NO_PATHCONV=1 codex mcp add jev --env "TYPESAFE_API_KEY=$key" --env "TYPESAFE_BASE_URL=$url" \
      --env "TYPESAFE_DEFAULT_MODEL=$model" -- cmd /c npx -y "$pkg" mcp >/dev/null
  else
    codex mcp add jev -- "${server[@]}" >/dev/null
  fi
  info "registered jev in Codex"
fi

if [ "$os" != windows ] && have opencode; then
  file=$HOME/.config/opencode/opencode.json
  mkdir -p "$(dirname "$file")"
  [ -s "$file" ] || echo '{}' >"$file"
  tmp=$(mktemp "$file.XXXXXX")
  { cp -p "$file" "$tmp" && jq --arg zsh "${server[0]}" --arg cmd "${server[2]}" \
    '.mcp.jev = {type: "local", command: [$zsh, "-lc", $cmd], enabled: true}' \
    "$file" >"$tmp" && mv -f "$tmp" "$file"; } || { rm -f "$tmp"; die "cannot update $file"; }
  info "registered jev in OpenCode"
fi

if have claude; then
  claude mcp remove jev -s user >/dev/null 2>&1 || true # the plugin brings its own server
  claude plugin marketplace add FrancoisChastel/jev-code >/dev/null 2>&1 || true
  claude plugin install jev-code@jev-code >/dev/null || die "cannot install the Claude Code plugin"
  info "installed the Claude Code plugin"
fi

if have pi; then
  pi install npm:@french-castle/jev-code >/dev/null || die "cannot install the pi package"
  info "installed the pi package"
fi

# 4. The skill for Codex, Pi, and OpenCode, then agy.
if [ -x "$repo/agent-tooling/sync-skill-surfaces.sh" ]; then
  "$repo/agent-tooling/sync-skill-surfaces.sh" || die "skill sync failed; see the errors above"
fi
agy_install=$HOME/Projects/antigravity-settings/install.sh
if [ "$os" != windows ] && [ -x "$agy_install" ]; then "$agy_install"; fi

# 5. Live check, through the same path that an MCP server uses.
cd "$(mktemp -d)"
if [ "$os" = windows ]; then
  npx -y "$pkg" doctor --live
else
  env -u TYPESAFE_API_KEY "${server[0]}" -lc "exec npx -y $pkg doctor --live"
fi
