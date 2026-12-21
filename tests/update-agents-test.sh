#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TEST_ROOT="$(mktemp -d)"
trap 'rm -rf "$TEST_ROOT"' EXIT

run_case() {
  local layout="$1"
  local case_root="$TEST_ROOT/$layout"
  local bin="$case_root/bin"
  local npm_prefix="$case_root/npm-prefix"
  local npm_log="$case_root/npm.log"
  local pi_log="$case_root/pi.log"
  local curl_log="$case_root/curl.log"
  local codex_package codex_bin_dir npm_windows_prefix=""

  case "$layout" in
    unix)
      codex_package="$npm_prefix/lib/node_modules/@openai/codex/bin/codex.js"
      codex_bin_dir="$npm_prefix/bin"
      ;;
    windows)
      codex_package="$npm_prefix/node_modules/@openai/codex/bin/codex.js"
      codex_bin_dir="$npm_prefix"
      npm_windows_prefix='C:\Users\Test\npm'
      ;;
  esac
  mkdir -p "$bin" "$codex_bin_dir" "$(dirname "$codex_package")"
  # On Git Bash, simulate the Unix CLI policy without changing npm layout.
  if [[ $OSTYPE == msys ]]; then
    printf '#!/usr/bin/env bash\necho Linux\n' > "$bin/uname"
    chmod +x "$bin/uname"
  fi

  cat > "$bin/claude" <<'EOF'
#!/usr/bin/env bash
case "${1:-}" in
  --version) echo '2.1.223 (Claude Code)' ;;
  update) exit 0 ;;
esac
EOF

  cat > "$bin/agy" <<'EOF'
#!/usr/bin/env bash
echo 'agy 1.5.15'
EOF

  cat > "$bin/pi" <<'EOF'
#!/usr/bin/env bash
printf '%s\n' "$*" >> "$PI_LOG"
case "$*" in
  'update'|'update --extensions') exit 0 ;;
  *) exit 1 ;;
esac
EOF

  cp "$bin/pi" "$case_root/pi-install-source"

  cat > "$bin/curl" <<'EOF'
#!/usr/bin/env bash
printf '%s\n' "$*" >> "$CURL_LOG"
case "$*" in
  '-fsSL https://pi.dev/install.sh')
    printf '%s\n' '#!/bin/sh' \
      'cp "$PI_INSTALL_SOURCE" "$PI_BIN"' \
      'chmod +x "$PI_BIN"'
    ;;
  *) exit 98 ;;
esac
EOF

  cat > "$bin/npm" <<'EOF'
#!/usr/bin/env bash
printf '%s\n' "$*" >> "$NPM_LOG"
case "$*" in
  'prefix -g')
    if [ -n "${NPM_WINDOWS_PREFIX:-}" ]; then
      printf '%s\r\n' "$NPM_WINDOWS_PREFIX"
    else
      printf '%s\n' "$NPM_PREFIX"
    fi
    ;;
  'view @openai/codex version') echo '0.146.1' ;;
  *) exit 99 ;;
esac
EOF

  if [ "$layout" = "windows" ]; then
    cat > "$bin/cygpath" <<'EOF'
#!/usr/bin/env bash
[ "$1" = "-u" ] && [ "$2" = "$NPM_WINDOWS_PREFIX" ]
printf '%s\n' "$NPM_PREFIX"
EOF
    chmod +x "$bin/cygpath"
  fi

  cat > "$codex_package" <<'EOF'
#!/usr/bin/env bash
echo 'codex-cli 0.146.1'
EOF

  chmod +x "$bin/claude" "$bin/npm" "$bin/pi" "$bin/curl" "$bin/agy" "$codex_package"
  if [ "$layout" = "unix" ]; then
    rmdir "$codex_bin_dir"
  else
    touch "$codex_bin_dir/.codex-interrupted"
    touch "$codex_bin_dir/.codex.cmd-interrupted"
  fi

  PATH="$bin:$codex_bin_dir:/usr/bin:/bin" \
    NPM_PREFIX="$npm_prefix" \
    NPM_WINDOWS_PREFIX="$npm_windows_prefix" \
    NPM_LOG="$npm_log" \
    PI_LOG="$pi_log" \
    CURL_LOG="$curl_log" \
    bash "$REPO_ROOT/agent-tooling/update-agents.sh" > "$case_root/output"

  test -x "$codex_bin_dir/codex"
  test ! -e "$codex_bin_dir/.codex-interrupted"
  if rg -F 'install -g @openai/codex' "$npm_log" >/dev/null; then
    echo "unexpected Codex reinstall for $layout layout" >&2
    return 1
  fi
  rg -F 'codex package present but bin link missing; relinking' "$case_root/output" >/dev/null
  rg -F 'codex already up to date; skipping npm install' "$case_root/output" >/dev/null
  rg -F 'pi update complete' "$case_root/output" >/dev/null
  rg -F 'pi extensions update complete' "$case_root/output" >/dev/null
  rg -F 'agy self-updates in the background' "$case_root/output" >/dev/null
  test "$(rg -c '^update$' "$pi_log")" -eq 1
  test "$(rg -c '^update --extensions$' "$pi_log")" -eq 1

  if [ "$layout" = "unix" ]; then
    test -L "$codex_bin_dir/codex"
    test "$(readlink "$codex_bin_dir/codex")" = '../lib/node_modules/@openai/codex/bin/codex.js'
  else
    test -f "$codex_bin_dir/codex.cmd"
    test ! -e "$codex_bin_dir/.codex.cmd-interrupted"
    rg -F 'node "%~dp0node_modules\@openai\codex\bin\codex.js" %*' \
      "$codex_bin_dir/codex.cmd" >/dev/null
  fi

  if [ "$layout" = "unix" ]; then
    rm "$codex_bin_dir/codex"
  fi
  cat > "$codex_bin_dir/codex" <<'EOF'
#!/usr/bin/env bash
# preserved launcher
echo 'codex-cli 0.146.1'
EOF
  chmod +x "$codex_bin_dir/codex"
  if [ "$layout" = "windows" ]; then
    printf '%s\r\n' '@REM preserved launcher' > "$codex_bin_dir/codex.cmd"
  fi

  PATH="$bin:/usr/bin:/bin" \
    NPM_PREFIX="$npm_prefix" \
    NPM_WINDOWS_PREFIX="$npm_windows_prefix" \
    NPM_LOG="$npm_log" \
    PI_LOG="$pi_log" \
    CURL_LOG="$curl_log" \
    bash "$REPO_ROOT/agent-tooling/update-agents.sh" > "$case_root/restricted-output" || true

  test "$(rg -c '^update$' "$pi_log")" -eq 2
  test "$(rg -c '^update --extensions$' "$pi_log")" -eq 2

  rg -F '# preserved launcher' "$codex_bin_dir/codex" >/dev/null
  if [ "$layout" = "windows" ]; then
    rg -F '@REM preserved launcher' "$codex_bin_dir/codex.cmd" >/dev/null
  fi

  rm "$bin/pi"
  PATH="$bin:$codex_bin_dir:/usr/bin:/bin" \
    NPM_PREFIX="$npm_prefix" \
    NPM_WINDOWS_PREFIX="$npm_windows_prefix" \
    NPM_LOG="$npm_log" \
    PI_LOG="$pi_log" \
    CURL_LOG="$curl_log" \
    PI_INSTALL_SOURCE="$case_root/pi-install-source" \
    PI_BIN="$bin/pi" \
    bash "$REPO_ROOT/agent-tooling/update-agents.sh" > "$case_root/install-output"

  test -x "$bin/pi"
  test "$(rg -c '^update$' "$pi_log")" -eq 2
  test "$(rg -c '^update --extensions$' "$pi_log")" -eq 2
  rg -F -- '-fsSL https://pi.dev/install.sh' "$curl_log" >/dev/null
  rg -F 'pi installed' "$case_root/install-output" >/dev/null
  if rg -F 'antigravity' "$curl_log" >/dev/null; then
    echo "agy install ran although agy is on PATH" >&2
    return 1
  fi

  if [ "$layout" = "unix" ]; then
    rm "$codex_bin_dir/codex"
    rmdir "$codex_bin_dir"
    chmod 555 "$npm_prefix"
    if [ -w "$npm_prefix" ]; then
      echo 'SKIP unwritable npm prefix test: chmod 555 leaves the prefix writable'
      chmod 755 "$npm_prefix"
      return
    fi
    if PATH="$bin:/usr/bin:/bin" \
      NPM_PREFIX="$npm_prefix" \
      NPM_WINDOWS_PREFIX="$npm_windows_prefix" \
      NPM_LOG="$npm_log" \
      PI_LOG="$pi_log" \
      CURL_LOG="$curl_log" \
      bash "$REPO_ROOT/agent-tooling/update-agents.sh" > "$case_root/write-failure-output" 2>&1; then
      echo "unexpected success with unwritable npm prefix" >&2
      return 1
    fi
    chmod 755 "$npm_prefix"
    rg -F 'could not restore a runnable codex launcher; reinstalling' \
      "$case_root/write-failure-output" >/dev/null
    if ! rg -F 'codex install failed' "$case_root/write-failure-output" >/dev/null; then
      cat "$case_root/write-failure-output" >&2
      return 1
    fi
    rg -F 'Agent CLIs done' "$case_root/write-failure-output" >/dev/null
    test "$(rg -c '^update$' "$pi_log")" -eq 3
    test "$(rg -c '^update --extensions$' "$pi_log")" -eq 3
  fi
}

# agent-scripts#93: an SSH login shell on Windows has no ~/.local/bin on PATH.
# `uname` is a stub, so the case runs on any host. claude.exe is a stub too; the
# plain `claude` copy lets a non-Windows host find it by name.
claude_case() { # name kernel with_exe(1|0) with_pi(1|0)
  local name="$1" kernel="$2" with_exe="$3" with_pi="$4"
  local root="$TEST_ROOT/claude-$name" f
  mkdir -p "$root/bin" "$root/home/.local/bin"
  printf '#!/usr/bin/env bash\necho %s\n' "$kernel" > "$root/bin/uname"
  cat > "$root/bin/curl" <<'EOF'
#!/usr/bin/env bash
printf '%s\n' "$*" >> "$CURL_LOG"
exit 98
EOF
  chmod +x "$root/bin/uname" "$root/bin/curl"
  if [ "$with_exe" = 1 ]; then
    for f in claude claude.exe; do
      printf '#!/usr/bin/env bash\nprintf "%%s\\n" "claude $*" >> "$CLAUDE_LOG"\n' \
        > "$root/home/.local/bin/$f"
      chmod +x "$root/home/.local/bin/$f"
    done
  fi
  if [ "$with_pi" = 1 ]; then
    cat > "$root/bin/pi" <<'EOF'
#!/usr/bin/env bash
printf '%s\n' "$*" >> "$PI_LOG"
EOF
    chmod +x "$root/bin/pi"
  fi
  : > "$root/curl.log"
  : > "$root/claude.log"
  : > "$root/pi.log"
  PATH="$root/bin:/usr/bin:/bin" HOME="$root/home" \
    CURL_LOG="$root/curl.log" CLAUDE_LOG="$root/claude.log" PI_LOG="$root/pi.log" \
    bash "$REPO_ROOT/agent-tooling/update-agents.sh" > "$root/output" 2>&1 || true
}

claude_case ssh-windows MINGW64_NT-10.0 1 1
rg -Fx 'claude update' "$TEST_ROOT/claude-ssh-windows/claude.log" >/dev/null
# An installed pi is not updated on Windows.
rg -F 'pi skipped on Windows' "$TEST_ROOT/claude-ssh-windows/output" >/dev/null
if [ -s "$TEST_ROOT/claude-ssh-windows/pi.log" ]; then
  echo "pi ran on Windows" >&2
  exit 1
fi
if rg -F 'claude.ai' "$TEST_ROOT/claude-ssh-windows/curl.log" >/dev/null; then
  echo "claude install ran although claude.exe is in ~/.local/bin" >&2
  exit 1
fi

claude_case no-claude-windows MINGW64_NT-10.0 0 0
rg -F 'claude not found; install it from PowerShell' "$TEST_ROOT/claude-no-claude-windows/output" >/dev/null
# A missing pi is not installed on Windows.
rg -F 'pi skipped on Windows' "$TEST_ROOT/claude-no-claude-windows/output" >/dev/null
if rg -F 'pi.dev' "$TEST_ROOT/claude-no-claude-windows/curl.log" >/dev/null; then
  echo "pi install.sh ran on Windows" >&2
  exit 1
fi
if rg -F 'claude.ai' "$TEST_ROOT/claude-no-claude-windows/curl.log" >/dev/null; then
  echo "install.sh ran on Windows" >&2
  exit 1
fi
rg -F 'agy skipped on Windows' "$TEST_ROOT/claude-no-claude-windows/output" >/dev/null
if rg -F 'antigravity' "$TEST_ROOT/claude-no-claude-windows/curl.log" >/dev/null; then
  echo "agy install.sh ran on Windows" >&2
  exit 1
fi

claude_case no-claude-linux Linux 0 0
rg -F -- '-fsSL https://claude.ai/install.sh' "$TEST_ROOT/claude-no-claude-linux/curl.log" >/dev/null
rg -F -- '-fsSL https://pi.dev/install.sh' "$TEST_ROOT/claude-no-claude-linux/curl.log" >/dev/null
rg -F -- '-fsSL https://antigravity.google/cli/install.sh' "$TEST_ROOT/claude-no-claude-linux/curl.log" >/dev/null

run_case unix
run_case windows

echo 'update-agents tests passed'
