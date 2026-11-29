#!/usr/bin/env bash
# Upgrade the Codex plugins that sources.json marks "codexUpgrade": "manual".
# The routine refresh (update-plugins.sh) skips them, because each upgrade
# can change the plugin hooks, and Codex then asks to approve them again.
# Usage: upgrade-codex-plugins.sh [source-id ...]   (default: all manual ones)
# After the run, start Codex and approve the hooks once (/hooks).
set -euo pipefail

sources="$(dirname "${BASH_SOURCE[0]}")/sources.json"
command -v codex >/dev/null || { echo "codex CLI not found" >&2; exit 1; }

if [ "$#" -eq 0 ]; then
  # shellcheck disable=SC2046 # source ids have no spaces
  set -- $(jq -r '.sources[] | select(.plugin.codexUpgrade == "manual") | .id' "$sources")
fi

status=0
for id in "$@"; do
  read -r name marketplace < <(jq -r --arg id "$id" \
    '.sources[] | select(.id == $id) | "\(.plugin.name // "") \(.plugin.marketplaces.codex // "")"' "$sources") || true
  if [ -z "${marketplace:-}" ]; then
    echo "$id: no Codex marketplace in sources.json; skipped" >&2
    status=1
    continue
  fi
  echo "== $id: upgrading marketplace $marketplace"
  if codex plugin marketplace upgrade "$marketplace" && codex plugin add "$name@$marketplace"; then
    echo "$id: $name@$marketplace upgraded"
  else
    echo "$id: upgrade failed" >&2
    status=1
  fi
done

[ "$status" -eq 0 ] && echo "Done. Start Codex and approve the changed hooks once."
exit "$status"
