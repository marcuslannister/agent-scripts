#!/usr/bin/env bash
set -euo pipefail

for required_tool in bash git python3 node npm jq; do
  command -v "$required_tool" >/dev/null 2>&1 && continue
  printf 'error: required tool not found: %s\n' "$required_tool" >&2
  case "$required_tool" in
    python3) echo "Install Python 3, then install PyYAML: python3 -m pip install pyyaml" >&2 ;;
    node|npm) echo "Install Node.js with npm: https://nodejs.org/" >&2 ;;
    jq) echo "Install jq: https://jqlang.org/download/" >&2 ;;
    *) echo "Install $required_tool and retry." >&2 ;;
  esac
  exit 1
done

SCRIPT_DIR="$(cd -- "${BASH_SOURCE[0]%/*}" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
VIDEO_DIR="$REPO_ROOT/skills/video-transcript-downloader"

if ! node -e 'const [M, m] = process.versions.node.split(".").map(Number); process.exit(M > 22 || (M === 22 && m >= 18) ? 0 : 1)' >/dev/null 2>&1; then
  echo "error: Node.js 22.18 or newer is required." >&2
  echo "Install a current Node.js release: https://nodejs.org/" >&2
  exit 1
fi
if ! python3 -c 'import yaml' >/dev/null 2>&1; then
  echo "error: required Python package not found: PyYAML" >&2
  echo "Install it: python3 -m pip install pyyaml" >&2
  exit 1
fi

[ -d "$REPO_ROOT/node_modules" ] || { echo "error: browser helper dependencies not installed." >&2; echo "Install them: npm ci" >&2; exit 1; }
[ -d "$VIDEO_DIR/node_modules" ] || { echo "error: video downloader dependencies not installed." >&2; echo "Install them: npm ci --prefix skills/video-transcript-downloader" >&2; exit 1; }

# Git Bash otherwise copies the target of ln -s instead of creating a link.
if [[ ${OSTYPE:-} == msys* ]]; then
  export MSYS=winsymlinks:nativestrict
fi

exec python3 "$SCRIPT_DIR/verify_runner.py"
