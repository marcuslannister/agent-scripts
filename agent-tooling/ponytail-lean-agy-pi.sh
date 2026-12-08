#!/usr/bin/env bash
# Make the ponytail helper skills manual-only in Antigravity CLI (agy) and Pi,
# matching claude-code-settings hooks/ponytail-lean.sh. A plugin update replaces
# the installed files, so update-plugins.sh runs this after plugin refresh.
# Codex is left out: Codex trusts a plugin by a hash of its whole content, so
# editing files inside ~/.codex/plugins/cache/ponytail breaks its hooks until
# re-approved in a Codex TUI.
# Prints one result line for each CLI. Exits 1 when a skill's frontmatter lacks
# its expected name line.
set -euo pipefail

skills=(ponytail-gain ponytail-help ponytail-debt ponytail-audit)
failed=0

patch_target() { # label root
  local label="$1" root="$2"
  if [ ! -d "$root/skills" ]; then
    printf 'ponytail lean patch, %s: not found (%s)\n' "$label" "$root/skills"
    return 0
  fi
  local skill file tmp rc changed=0 target_failed=0
  for skill in "${skills[@]}"; do
    file="$root/skills/$skill/SKILL.md"
    if [ ! -f "$file" ]; then
      printf 'ponytail-lean: missing %s\n' "$file" >&2
      target_failed=1
      continue
    fi
    tmp="$(mktemp "$file.XXXXXX")"
    cp -p "$file" "$tmp"
    rc=0
    awk -v n="name: $skill" '
      BEGIN { cr = "" }
      {
        line = $0
        if (sub(/\r$/, "", line)) cr = "\r"
        l[NR] = line
      }
      NR == 1 && l[1] != "---" { bad = 1 }
      NR > 1 && !end && l[NR] == "---" { end = NR }
      !end && l[NR] == n { name = NR }
      !end && l[NR] == "disable-model-invocation: true" { flag = 1 }
      END {
        if (bad || !end || !name) exit 2
        if (flag) exit 3
        for (i = 1; i <= NR; i++) {
          print l[i] cr
          if (i == name) print "disable-model-invocation: true" cr
        }
      }
    ' "$file" > "$tmp" || rc=$?
    case "$rc" in
      0) mv -f "$tmp" "$file"; changed=1 ;;
      3) rm -f "$tmp" ;;
      2) rm -f "$tmp"; printf 'ponytail-lean: anchor not found in %s; patch skipped\n' "$file" >&2; target_failed=1 ;;
      *) rm -f "$tmp"; target_failed=1 ;;
    esac
  done
  if [ "$target_failed" -ne 0 ]; then
    failed=1
  elif [ "$changed" -eq 1 ]; then
    printf 'ponytail lean patch, %s: patched\n' "$label"
  else
    printf 'ponytail lean patch, %s: already patched\n' "$label"
  fi
}

patch_target "agy" "$HOME/.gemini/config/plugins/ponytail"
patch_target "Pi" "$HOME/.pi/agent/git/github.com/DietrichGebert/ponytail"

exit "$failed"
