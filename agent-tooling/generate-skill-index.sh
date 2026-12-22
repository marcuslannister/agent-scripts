#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd -- "${BASH_SOURCE[0]%/*}" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
PY="$SCRIPT_DIR/tooling.py"; [ -f "$PY" ] || PY="$REPO_ROOT/agent-tooling/tooling.py"; [ -f "$PY" ] || PY="${AGENT_SCRIPTS_TOOLING_PY:-$PY}"
AGENT_SCRIPTS_REPO_ROOT="$REPO_ROOT" exec python3 "$PY" skill-index "$@"
