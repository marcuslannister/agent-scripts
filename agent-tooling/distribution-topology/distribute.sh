#!/usr/bin/env bash
set -euo pipefail
MODULE_DIR="$(cd -- "${BASH_SOURCE[0]%/*}" && pwd)"
REPO_ROOT="$(cd "$MODULE_DIR/../.." && pwd)"
PY="$REPO_ROOT/agent-tooling/tooling.py"; [ -f "$PY" ] || PY="${AGENT_SCRIPTS_TOOLING_PY:-$PY}"
AGENT_SCRIPTS_REPO_ROOT="$REPO_ROOT" exec python3 "$PY" distribute "$@"
