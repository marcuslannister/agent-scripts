#!/usr/bin/env bash
set -euo pipefail

for required_tool in bash git python3 node npm jq; do
  if command -v "$required_tool" >/dev/null 2>&1; then
    continue
  fi

  printf 'error: required tool not found: %s\n' "$required_tool" >&2
  case "$required_tool" in
    python3) echo "Install Python 3, then install PyYAML: python3 -m pip install pyyaml" >&2 ;;
    node|npm) echo "Install Node.js with npm: https://nodejs.org/" >&2 ;;
    jq) echo "Install jq: https://jqlang.org/download/" >&2 ;;
    *) echo "Install $required_tool and retry." >&2 ;;
  esac
  exit 1
done

if ! node -e 'const [major, minor] = process.versions.node.split(".").map(Number); process.exit(major > 22 || (major === 22 && minor >= 18) ? 0 : 1)' >/dev/null 2>&1; then
  echo "error: Node.js 22.18 or newer is required." >&2
  echo "Install a current Node.js release: https://nodejs.org/" >&2
  exit 1
fi

if ! python3 -c 'import yaml' >/dev/null 2>&1; then
  echo "error: required Python package not found: PyYAML" >&2
  echo "Install it: python3 -m pip install pyyaml" >&2
  exit 1
fi

SCRIPT_DIR="$(cd -- "${BASH_SOURCE[0]%/*}" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
VIDEO_DIR="$REPO_ROOT/skills/video-transcript-downloader"

if [ ! -d "$REPO_ROOT/node_modules" ]; then
  echo "error: browser helper dependencies not installed." >&2
  echo "Install them: npm ci" >&2
  exit 1
fi

if [ ! -d "$VIDEO_DIR/node_modules" ]; then
  echo "error: video downloader dependencies not installed." >&2
  echo "Install them: npm ci --prefix skills/video-transcript-downloader" >&2
  exit 1
fi

section() {
  printf '\n==> %s\n' "$1"
}

cd "$REPO_ROOT"

section "Upstream overlay"
agent-tooling/sync-upstream-overlay.sh --check

section "Bash syntax"
while IFS= read -r -d '' candidate; do
  [ -f "$candidate" ] || continue
  first_line=
  IFS= read -r first_line < "$candidate" || true
  case "$candidate:$first_line" in
    *.sh:*|*:'#!'*bash*) bash -n "$candidate" ;;
  esac
done < <(git ls-files -co --exclude-standard -z)

section "Skill front matter"
agent-tooling/validate-skills

section "Skill topology cutover policy"
agent-tooling/test-skill-topology-policy

# Git Bash otherwise copies the target of ln -s instead of creating a link.
if [[ $OSTYPE == msys ]]; then
  export MSYS=winsymlinks:nativestrict
fi

section "Updater and copy regressions"
for test_file in tests/*-test.sh; do
  bash "$test_file"
done

section "Global rules"
for test_file in global/tests/*-test.sh; do
  bash "$test_file"
done

section "Skill self-tests"
for test_file in skills/*/scripts/test-*.sh other-skills/marcus/*/test-*.sh; do
  # The octopool audit is macOS only: BSD `stat -f`, /bin/zsh, and real symlinks.
  if [[ $test_file == */test-octopool-audit.sh && $OSTYPE != darwin* ]]; then
    printf 'SKIP %s: macOS only\n' "$test_file"
    continue
  fi
  printf 'run %s\n' "$test_file"
  bash "$test_file"
done

section "Browser helper"
node --test scripts/browser-tools-profile.test.ts
node scripts/browser-tools.ts --help >/dev/null

section "Video downloader"
(
  cd "$VIDEO_DIR"
  node -e "import('youtube-transcript-plus').then(m => { if (typeof m.YoutubeTranscript?.fetchTranscript !== 'function') process.exit(1); })"
  ./scripts/vtd.js transcript --help >/dev/null
)

printf '\nVerification passed.\n'
