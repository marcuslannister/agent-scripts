#!/usr/bin/env bash
# Shared staging and source-clone cache helpers (backed by agent-tooling/tooling.py).
_STAGING_PY="$(cd -- "${BASH_SOURCE[0]%/*}" && pwd)/tooling.py"
source_cache_dir()            { printf '%s/.cache/agent-scripts/source-clones/%s' "$1" "$2"; }
refresh_cached_clone()        { python3 "$_STAGING_PY" refresh-clone "$1" "$2"; }
copy_contents_match()         { python3 "$_STAGING_PY" contents-match "$1" "$2"; }
install_stage_tree()          { python3 "$_STAGING_PY" install-stage "$1" "$2"; }
inspect_stage_tree()          { python3 "$_STAGING_PY" inspect-stage "$1" "$2"; }
write_staging_source_json()   { python3 "$_STAGING_PY" write-source-json "$1" "$2" "$3"; }
fetch_well_known_skills()     { python3 "$_STAGING_PY" fetch-well-known "$1" "$2"; }
write_well_known_source_json(){ python3 "$_STAGING_PY" write-well-known-json "$1" "$2" "$3"; }
clear_staging_gitignore()     { [ -f "$1/.gitignore" ] || return 0; remove_gitignore_block "$1/.gitignore" "$2"; }
