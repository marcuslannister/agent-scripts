#!/usr/bin/env bash
# Upgrade the Codex plugins that sources.json marks "codexUpgrade": "manual".
# The routine refresh (update-plugins.sh) skips them, because each upgrade
# can change the plugin hooks, and Codex then asks to approve them again.
# Usage: update-codex-plugins.sh [source-id ...]   (default: all manual ones)
# After the run, start Codex and approve the hooks once (/hooks).
set -euo pipefail

script_dir="$(dirname "${BASH_SOURCE[0]}")"
sources="$script_dir/sources.json"
command -v codex >/dev/null || { echo "codex CLI not found" >&2; exit 1; }

# Native Windows jq writes CRLF. Keep jq's failure status with pipefail.
jq() { command jq "$@" | tr -d '\r'; }

if [ "$#" -eq 0 ]; then
  ids="$(jq -r '.sources[] | select(.plugin.codexUpgrade == "manual") | .id' "$sources")"
  while IFS= read -r id; do
    [ -z "$id" ] || set -- "$@" "$id"
  done <<< "$ids"
fi

status=0
upgraded=0
for id in "$@"; do
  plugin="$(jq -r --arg id "$id" \
    '.sources[] | select(.id == $id) | "\(.plugin.name // "") \(.plugin.marketplaces.codex // "")"' "$sources")"
  read -r name marketplace <<< "$plugin"
  if [ -z "${marketplace:-}" ]; then
    echo "$id: no Codex marketplace in sources.json; skipped" >&2
    status=1
    continue
  fi
  echo "== $id: upgrading marketplace $marketplace"
  if codex plugin marketplace upgrade "$marketplace" && codex plugin add "$name@$marketplace"; then
    upgraded=1
    echo "$id: $name@$marketplace upgraded"
    if [ "$id" = nowledge-mem ]; then
      bash "$script_dir/nowledge-lean-codex-pi.sh" --codex-only || status=1
    fi
  else
    echo "$id: upgrade failed" >&2
    status=1
  fi
done

if [ "$upgraded" -eq 1 ]; then
  echo "Start Codex and use /hooks to review any hooks that need approval."
fi
exit "$status"
