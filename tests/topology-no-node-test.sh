#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TMP_ROOT="$(mktemp -d)"
trap 'rm -rf "$TMP_ROOT"' EXIT

mkdir -p "$TMP_ROOT/bin"
test_path="$TMP_ROOT/bin"
if [[ $OSTYPE == msys ]]; then
  # Native Git and Python need Git Bash runtime DLLs and helper executables.
  test_path+=:/mingw64/bin:/usr/bin:/bin
  tools=(jq python3 rg)
else
  tools=(bash git jq python3 rg awk basename cat chmod cmp cp curl cut
    date diff dirname du find gitleaks grep gzip head id ln mkdir mktemp mv perl
    readlink rm rmdir rsync sed sha256sum shasum sort stat tar touch tr uname uniq wc xargs)
fi
# Use only fixture dependencies. Run each tool in place so Windows shims can
# still find their sidecar files.
for tool in "${tools[@]}"; do
  # Claude Code puts an rm guard first on PATH. The guard runs the next rm on PATH, which here is this wrapper, so it loops. Use the system rm.
  lookup_path=$PATH
  if [[ $tool == rm ]]; then lookup_path=/usr/bin:/bin; fi
  if executable="$(PATH=$lookup_path command -v "$tool")"; then
    printf '#!/bin/bash\nexec %q "$@"\n' "$executable" > "$TMP_ROOT/bin/$tool"
    chmod +x "$TMP_ROOT/bin/$tool"
  fi
done

if PATH="$test_path" command -v node >/dev/null 2>&1; then
  echo "FAIL: node remained available in no-node regression" >&2
  exit 1
fi

PATH="$test_path" "$REPO_ROOT/agent-tooling/update-skill-topology.sh" --help >/dev/null

for test_file in \
  generate-skills-matrix-test.sh \
  sync-skill-surfaces-test.sh \
  topology-cutover-policy-test.sh \
  topology-human-reporting-test.sh \
  update-skill-topology-acquire-test.sh
do
  PATH="$test_path" bash "$REPO_ROOT/tests/$test_file" >/dev/null
done

echo "topology no-Node tests passed"
