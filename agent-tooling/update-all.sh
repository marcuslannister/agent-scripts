#!/usr/bin/env bash
set -uo pipefail
# Top-level updater (ADR-0009): CLIs, best-effort plugins, acquire, matrix,
# distribute, best-effort Antigravity settings. Ships by default; --no-ship opts out.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

section()     { printf '\n\033[1;33m>>> %s\033[0m\n' "$*"; }
info()        { printf '\033[0;32m==>\033[0m %s\n' "$*"; }
warn()        { printf '\033[0;31m!!!\033[0m %s\n' "$*" >&2; }
status_line() { [ "$2" -eq 0 ] && printf '\033[0;32m✓\033[0m %s\n' "$1" || printf '\033[0;31m✗\033[0m %s\n' "$1"; }

ship=1
for arg in "$@"; do
  case "$arg" in
    -h|--help)
      printf 'Usage: update-all.sh [--no-ship]\n\nUpdate agent CLIs, native plugins, staged skills, matrix, and surfaces.\n'
      exit 0 ;;
    --no-ship) ship=0 ;;
    *) warn "unknown option: $arg"; printf 'Run update-all.sh --help for usage.\n' >&2; exit 2 ;;
  esac
done

prepare_ship() {
  local changes
  section "Preparing ship"
  if ! command -v git >/dev/null 2>&1 || ! git -C "$REPO_ROOT" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    warn "ship requires this script to run from a Git repository (use --no-ship elsewhere)"; return 1
  fi
  changes="$(git -C "$REPO_ROOT" status --porcelain)" || { warn "could not inspect the Git worktree"; return 1; }
  if [ -n "$changes" ]; then
    warn "ship requires a clean worktree before updates run (use --no-ship for a review run)"
    printf '%s\n' "$changes" >&2; return 1
  fi
  git -C "$REPO_ROOT" pull --ff-only || { warn "could not fast-forward the current branch before updating"; return 1; }
}

record_changelog() {
  local changelog="$REPO_ROOT/CHANGELOG.md" revs="" p name commit entry tmp
  [ -f "$changelog" ] || { warn "missing changelog: $changelog"; return 1; }
  while IFS= read -r p; do
    [ -n "$p" ] || continue
    name="${p#other-skills/}"; name="${name%%/*}"
    commit="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("commit",""))' "$REPO_ROOT/$p" 2>/dev/null || true)"
    [ -n "$commit" ] && revs+="${revs:+, }$name ${commit:0:7}"
  done < <(git -C "$REPO_ROOT" diff --name-only -- ':(glob)other-skills/*/.source.json')
  if [ -n "$revs" ]; then
    entry="- Refreshed staged third-party skills ($revs) and regenerated the selection-preserving skills matrix."
  else
    entry="- Refreshed tracked skills and regenerated the selection-preserving skills matrix."
  fi
  tmp="$(mktemp "$changelog.tmp.XXXXXX")" || return 1
  if ! awk -v entry="$entry" '
      !ins && $0 == "## Unreleased" { print; print ""; print entry; print ""; ins=1; sb=1; next }
      sb && $0 == "" { sb=0; next }
      { sb=0; print }
      END { if (!ins) exit 1 }
    ' "$changelog" > "$tmp"; then
    rm -f "$tmp"; warn "could not add the skill refresh to the Unreleased changelog"; return 1
  fi
  mv "$tmp" "$changelog"
  info "changelog: ${entry#- }"
}

ship_changes() {
  local changes
  section "Validating ship"
  "$SCRIPT_DIR/verify.sh" || { warn "verification failed; changes were not committed or pushed"; return 1; }
  changes="$(git -C "$REPO_ROOT" status --porcelain)" || return 1
  section "Shipping skill refresh"
  if [ -z "$changes" ]; then info "no tracked changes to ship"; git -C "$REPO_ROOT" status -sb; return 0; fi
  record_changelog || return 1
  git -C "$REPO_ROOT" diff --check || return 1
  git -C "$REPO_ROOT" add -A || return 1
  if git -C "$REPO_ROOT" diff --cached --quiet; then info "no staged changes to ship"; return 0; fi
  git -C "$REPO_ROOT" diff --cached --check || return 1
  git -C "$REPO_ROOT" commit -m "chore: refresh staged skills" || return 1
  git -C "$REPO_ROOT" push || return 1
  git -C "$REPO_ROOT" pull --ff-only || return 1
  changes="$(git -C "$REPO_ROOT" status --porcelain)" || return 1
  if [ -n "$changes" ]; then warn "ship completed with remaining worktree changes"; printf '%s\n' "$changes" >&2; return 1; fi
  git -C "$REPO_ROOT" status -sb
}

[ "$ship" -eq 0 ] || prepare_ship || exit 1

agents_status=0 plugins_status=0 acquire_status=0 matrix_status=0 distribute_status=0 antigravity_status=0
section "Updating agent CLIs";         "$SCRIPT_DIR/update-agents.sh" || agents_status=$?
section "Refreshing native plugins";   "$SCRIPT_DIR/update-plugins.sh" || plugins_status=$?
section "Acquiring skill topology";    "$SCRIPT_DIR/update-skill-topology.sh" || acquire_status=$?
section "Refreshing skills matrix";    "$SCRIPT_DIR/generate-skills-matrix.sh" > "$SCRIPT_DIR/skills-matrix.md.tmp" && mv "$SCRIPT_DIR/skills-matrix.md.tmp" "$SCRIPT_DIR/skills-matrix.md" || matrix_status=$?
section "Distributing skill surfaces"; "$SCRIPT_DIR/sync-skill-surfaces.sh" || distribute_status=$?

section "Applying Antigravity settings"
antigravity_dir="$HOME/Projects/antigravity-settings"
if [ ! -d "$antigravity_dir" ]; then printf 'antigravity-settings is not cloned; skipping\n'
elif [ -x "$antigravity_dir/install.sh" ]; then "$antigravity_dir/install.sh" || antigravity_status=$?
else warn "$antigravity_dir/install.sh is missing or not executable"; antigravity_status=1
fi

section "Summary"
status_line "agent CLIs" "$agents_status"
status_line "native plugins" "$plugins_status"
status_line "skill acquire" "$acquire_status"
status_line "skills matrix" "$matrix_status"
status_line "skill distribute" "$distribute_status"
status_line "antigravity settings" "$antigravity_status"

(( agents_status != 0 || acquire_status != 0 || matrix_status != 0 || distribute_status != 0 )) && exit 1
[ "$ship" -eq 0 ] || ship_changes || exit 1
exit 0
