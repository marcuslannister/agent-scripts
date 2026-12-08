#!/usr/bin/env bash
set -uo pipefail

# Best-effort native plugin refresh (ADR-0009). Runs the native update commands
# for every plugin source in sources.json, honors manual-upgrade markers, and
# never fails the run: a broken update is one warning line, not a stopped
# updater. Installs and registry repair stay operator actions
# (repair-codex-registry.sh for a desynced Codex registry).

SCRIPT_DIR="$(cd -- "${BASH_SOURCE[0]%/*}" && pwd)"
SOURCES_PATH="$SCRIPT_DIR/sources.json"

info() { printf '\033[0;32m==>\033[0m %s\n' "$*"; }
warn() { printf '\033[0;31m!!!\033[0m %s\n' "$*" >&2; }
# `codex plugin list` can hang for minutes. timeout exits 124 (a failed inventory for the caller);
# the message goes into the captured output so the caller's warning shows the cause.
with_timeout() {
  local rc
  if command -v timeout >/dev/null 2>&1; then timeout 60 "$@"; else "$@"; fi
  rc=$?
  [ "$rc" -eq 124 ] && echo "❌ timed out after 60s: $*"
  return "$rc"
}

if [ ! -f "$SOURCES_PATH" ] || ! command -v jq >/dev/null 2>&1; then
  warn "cannot refresh plugins: missing sources.json or jq"
  exit 0
fi

# Native jq.exe on Windows writes CRLF; the stray \r ends up in marketplace
# names and plugin ids. Strip it; pipefail keeps jq's exit status for -e.
jq() { command jq "$@" | tr -d '\r'; }

run_native() { # label command...
  local label="$1" output
  shift
  if output="$("$@" 2>&1)"; then
    return 0
  fi
  warn "$label: ${output//$'\n'/ }"
  return 1
}

CLAUDE_INSTALLED=
CODEX_INSTALLED=

plugin_installed() { # installed_list plugin_id
  [ -n "$1" ] && printf '%s\n' "$1" | rg -Fxq -- "$2"
}

# An SSH login shell in Git Bash has no ~/.local/bin on PATH, where the native
# installer puts claude.exe (agent-scripts#93). Same rule as update-agents.sh.
case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*)
    if ! command -v claude >/dev/null 2>&1 && [ -f "$HOME/.local/bin/claude.exe" ]; then
      PATH="$PATH:$HOME/.local/bin"
    fi
    ;;
esac

# An unreadable inventory is reported, never treated as "nothing installed":
# that would silently skip every plugin update behind a "not installed" line.
claude_inventory_ok=0
if command -v claude >/dev/null 2>&1; then
  if ! claude_inventory="$(claude plugin list --json 2>&1)"; then
    warn "Claude plugin inventory failed; skipping Claude plugin refresh: ${claude_inventory//$'\n'/ }"
  elif ! jq -e 'type == "array"' >/dev/null 2>&1 <<< "$claude_inventory"; then
    warn "Claude plugin inventory returned invalid JSON; skipping Claude plugin refresh"
  else
    claude_inventory_ok=1
    CLAUDE_INSTALLED="$(jq -r '.[].id' <<< "$claude_inventory")"
  fi
else
  info "claude CLI not found; skipping Claude plugin refresh"
fi

if [ "$claude_inventory_ok" -eq 1 ]; then
  while IFS=$'\t' read -r source_id plugin_name marketplace; do
    [ -n "$source_id" ] || continue
    plugin_id="$plugin_name@$marketplace"
    run_native "$source_id: Claude marketplace update failed" \
      claude plugin marketplace update "$marketplace" || continue
    if plugin_installed "$CLAUDE_INSTALLED" "$plugin_id"; then
      run_native "$source_id: Claude plugin update failed" \
        claude plugin update "$plugin_id" \
        && info "$source_id: Claude plugin $plugin_id refreshed"
    else
      info "$source_id: Claude plugin $plugin_id not installed; skipping (install once with: claude plugin install $plugin_id)"
    fi
  done < <(jq -r '.sources[] | select(.plugin.marketplaces.claude != null) |
    [.id, .plugin.name, .plugin.marketplaces.claude] | @tsv' "$SOURCES_PATH")
fi

codex_inventory_ok=0
if command -v codex >/dev/null 2>&1; then
  # The remote marketplace fetch is what hangs; sources.json lists only local marketplaces. Old Codex ignores the key.
  if ! codex_inventory="$(with_timeout codex plugin list --json -c features.remote_plugin=false 2>&1)"; then
    warn "Codex plugin inventory failed; skipping Codex plugin refresh: ${codex_inventory//$'\n'/ }"
  elif ! jq -e '(.installed // []) | type == "array"' >/dev/null 2>&1 <<< "$codex_inventory"; then
    warn "Codex plugin inventory returned invalid JSON; skipping Codex plugin refresh"
  else
    codex_inventory_ok=1
    CODEX_INSTALLED="$(jq -r '(.installed // [])[] | select(.installed == true) | .pluginId' <<< "$codex_inventory")"
  fi
else
  info "codex CLI not found; skipping Codex plugin refresh"
fi

if [ "$codex_inventory_ok" -eq 1 ]; then
  while IFS=$'\t' read -r source_id plugin_name marketplace codex_upgrade; do
    [ -n "$source_id" ] || continue
    plugin_id="$plugin_name@$marketplace"
    if [ "$codex_upgrade" = manual ]; then
      info "$source_id: Codex marketplace $marketplace is manual-upgrade (ADR-0007); skipping"
      continue
    fi
    run_native "$source_id: Codex marketplace upgrade failed" \
      codex plugin marketplace upgrade "$marketplace" || continue
    if plugin_installed "$CODEX_INSTALLED" "$plugin_id"; then
      run_native "$source_id: Codex plugin refresh failed" \
        codex plugin add "$plugin_id" \
        && info "$source_id: Codex plugin $plugin_id refreshed"
    else
      info "$source_id: Codex plugin $plugin_id not installed; skipping (install once with: codex plugin add $plugin_id)"
    fi
  done < <(jq -r '.sources[] | select(.plugin.marketplaces.codex != null) |
    [.id, .plugin.name, .plugin.marketplaces.codex, (.plugin.codexUpgrade // "auto")] | @tsv' "$SOURCES_PATH")
fi

# A plugin update replaces patched plugin files. Reapply the patches from
# claude-code-settings now, so the next session starts lean.
for plugin in nowledge ponytail eli5; do
  lean_patch="$HOME/.claude/hooks/$plugin-lean.sh"
  if [ -f "$lean_patch" ]; then
    run_native "$plugin: lean context patch failed" bash "$lean_patch" \
      && info "$plugin: lean context patch applied"
  fi
done

# The Codex and Pi nowledge-mem plugins have no switch either. This repo owns
# their patch, and a plugin update replaces the patched files. The script
# prints one result line for each CLI. The Codex part is opt-in
# (NOWLEDGE_LEAN_CODEX=1) because Codex asks to approve the hooks after it.
if lean_out="$(bash "$SCRIPT_DIR/nowledge-lean-codex-pi.sh" 2>&1)"; then
  while IFS= read -r line; do
    case "$line" in
      *"not found"*) warn "$line" ;; # a moved install path must not pass silently
      *) info "$line" ;;
    esac
  done <<< "$lean_out"
else
  warn "nowledge (Codex, Pi): lean context patch failed: ${lean_out//$'\n'/ }"
fi

if [ -f "$SCRIPT_DIR/ponytail-lean-agy-pi.sh" ]; then
  if lean_out="$(bash "$SCRIPT_DIR/ponytail-lean-agy-pi.sh" 2>&1)"; then
    while IFS= read -r line; do
      case "$line" in
        *"not found"*) warn "$line" ;;
        *) info "$line" ;;
      esac
    done <<< "$lean_out"
  else
    warn "ponytail (agy, Pi): lean context patch failed: ${lean_out//$'\n'/ }"
  fi
fi

exit 0
