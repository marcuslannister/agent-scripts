#!/usr/bin/env bash
# Shared copy helpers (backed by agent-tooling/tooling.py).
_COPIES_PY="$(cd -- "${BASH_SOURCE[0]%/*}" && pwd)/tooling.py"
copy_warn()             { printf '\033[0;31m!!!\033[0m %s\n' "$*" >&2; }
hash_copy_dirs()        { python3 "$_COPIES_PY" hash-dirs "$@"; }
compute_copy_hash()     { local l; [ -d "$1" ] || { copy_warn "hash: not a directory: $1"; return 1; }; l="$(hash_copy_dirs "$1")" || return 1; printf '%s\n' "${l##*$'\t'}"; }
copy_is_adoptable()     { python3 "$_COPIES_PY" copy-adoptable "$1" "$2"; }
copy_dir_replace()      { python3 "$_COPIES_PY" copy-replace "$1" "$2"; }
install_skill_copy()    { python3 "$_COPIES_PY" install-copy "$@"; }
remove_gitignore_block(){ python3 "$_COPIES_PY" remove-gitignore "$1" "$2"; }
