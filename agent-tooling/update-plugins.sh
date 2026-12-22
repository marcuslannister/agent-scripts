#!/usr/bin/env bash
# Best-effort native plugin refresh; honors codexUpgrade (ADR-0007, ADR-0009).
set -euo pipefail
SCRIPT_DIR="$(cd -- "${BASH_SOURCE[0]%/*}" && pwd)"
PY="$SCRIPT_DIR/tooling.py"; [ -f "$PY" ] || PY="${AGENT_SCRIPTS_TOOLING_PY:-$PY}"
AGENT_SCRIPTS_REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)" exec python3 "$PY" update-plugins "$@"
