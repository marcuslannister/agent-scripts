#!/usr/bin/env bash
set -euo pipefail

# Plugin refresh helper (ADR-0009): best-effort native updates that honor
# manual-upgrade markers (ADR-0007) and never fail the run.

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TMP_ROOT="$(mktemp -d)"
trap 'rm -rf "$TMP_ROOT"' EXIT

FIXTURE="$TMP_ROOT/agent-tooling"
BIN="$TMP_ROOT/bin"
STATE="$TMP_ROOT/state"
mkdir -p "$FIXTURE" "$BIN" "$STATE"
# Keep the real ~/.claude hooks out of every run below.
export HOME="$TMP_ROOT/home"
unset CODEX_HOME # the nowledge patch reads it before ~/.codex
# The user's shell can set these (dotfiles .zshenv); each test case sets its own.
unset NOWLEDGE_LEAN_CODEX NMEM_FULL_CONTEXT
cp "$REPO_ROOT/agent-tooling/update-plugins.sh" \
  "$REPO_ROOT/agent-tooling/nowledge-lean-codex-pi.sh" \
  "$REPO_ROOT/agent-tooling/update-codex-plugins.sh" \
  "$REPO_ROOT/agent-tooling/ponytail-lean-agy-pi.sh" "$FIXTURE/"

cat > "$FIXTURE/sources.json" <<'JSON'
{
  "version": 2,
  "sources": [
    {
      "id": "waza",
      "classification": "dual-plugin",
      "repo": "tw93/Waza",
      "plugin": {
        "name": "waza",
        "marketplaces": { "claude": "waza", "codex": "waza" }
      }
    },
    {
      "id": "big-plugin",
      "classification": "dual-plugin",
      "repo": "example/big-plugin",
      "plugin": {
        "name": "big-plugin",
        "marketplaces": { "claude": "example", "codex": "big-plugin-local" },
        "codexUpgrade": "manual"
      }
    },
    {
      "id": "nowledge-mem",
      "plugin": {
        "name": "nowledge-mem",
        "marketplaces": { "codex": "nowledge-community" },
        "codexUpgrade": "manual"
      }
    },
    {
      "id": "absent-plugin",
      "classification": "plugin-claude-only",
      "repo": "example/absent",
      "plugin": {
        "name": "absent",
        "marketplaces": { "claude": "absent-marketplace" }
      }
    }
  ]
}
JSON

cat > "$BIN/claude" <<'BASH'
#!/usr/bin/env bash
printf '%s\n' "claude $*" >> "$PLUGIN_LOG"
case "$*" in
  'plugin list --json')
    printf '[{"id":"waza@waza"},{"id":"big-plugin@example"}]\n'
    ;;
  'plugin marketplace update example')
    printf 'boom: marketplace update failed\n' >&2
    exit 1
    ;;
  *) exit 0 ;;
esac
BASH
cat > "$BIN/codex" <<'BASH'
#!/usr/bin/env bash
printf '%s\n' "codex $*" >> "$PLUGIN_LOG"
case "$*" in
  'plugin list --json -c features.remote_plugin=false')
    printf '{"installed":[{"pluginId":"waza@waza","installed":true},{"pluginId":"nowledge-mem@nowledge-community","installed":true}]}\n'
    ;;
  *) exit 0 ;;
esac
BASH
chmod +x "$BIN/claude" "$BIN/codex"

PLUGIN_LOG="$STATE/calls.log"
: > "$PLUGIN_LOG"
PLUGIN_LOG="$PLUGIN_LOG" PATH="$BIN:$PATH" "$FIXTURE/update-plugins.sh" \
  > "$STATE/out" 2> "$STATE/err"

# Healthy Claude plugin: marketplace update then plugin update.
rg -Fx 'claude plugin marketplace update waza' "$PLUGIN_LOG" >/dev/null
rg -Fx 'claude plugin update waza@waza' "$PLUGIN_LOG" >/dev/null

# Manual-upgrade marker: the doomed Codex marketplace call never runs.
rg -q 'codex plugin marketplace upgrade big-plugin-local' "$PLUGIN_LOG" \
  && { echo "FAIL: manual-upgrade marketplace was upgraded anyway" >&2; exit 1; }
rg -F 'manual-upgrade (ADR-0007)' "$STATE/out" >/dev/null

# Codex refreshes what it actually has installed.
rg -Fx 'codex plugin marketplace upgrade waza' "$PLUGIN_LOG" >/dev/null
rg -Fx 'codex plugin add waza@waza' "$PLUGIN_LOG" >/dev/null

# A plugin that is not installed is reported, never installed silently.
rg -q 'claude plugin install' "$PLUGIN_LOG" \
  && { echo "FAIL: helper installed a plugin on its own" >&2; exit 1; }
rg -F 'absent-plugin: Claude plugin absent@absent-marketplace not installed' "$STATE/out" >/dev/null

# A failing marketplace update is one warning, and the run still succeeds.
rg -F 'big-plugin: Claude marketplace update failed' "$STATE/err" >/dev/null
rg -q 'claude plugin update big-plugin@example' "$PLUGIN_LOG" \
  && { echo "FAIL: plugin update ran after its marketplace update failed" >&2; exit 1; }

# Windows jq.exe writes CRLF; no \r may leak into marketplace names or ids.
CRLF_BIN="$TMP_ROOT/crlf-bin"
mkdir -p "$CRLF_BIN"
{
  printf '%s\n' '#!/usr/bin/env bash' 'set -o pipefail' \
    'case "$1" in -b|-br) echo "jq 1.6 does not support $1" >&2; exit 2 ;; esac'
  printf '%q "$@" | sed "s/\\$/\\r/"\n' "$(command -v jq)"
} > "$CRLF_BIN/jq"
chmod +x "$CRLF_BIN/jq"
: > "$PLUGIN_LOG"
PLUGIN_LOG="$PLUGIN_LOG" PATH="$CRLF_BIN:$BIN:$PATH" "$FIXTURE/update-plugins.sh" >/dev/null 2>&1
rg -Fx 'claude plugin marketplace update waza' "$PLUGIN_LOG" >/dev/null
rg -Fx 'claude plugin update waza@waza' "$PLUGIN_LOG" >/dev/null
rg -Fx 'codex plugin add waza@waza' "$PLUGIN_LOG" >/dev/null

# With no IDs, upgrade every manual plugin using exact names from the sources list.
: > "$PLUGIN_LOG"
PLUGIN_LOG="$PLUGIN_LOG" PATH="$CRLF_BIN:$BIN:$PATH" "$FIXTURE/update-codex-plugins.sh" >/dev/null
diff -u <(printf '%s\n' \
  'codex plugin marketplace upgrade big-plugin-local' \
  'codex plugin add big-plugin@big-plugin-local' \
  'codex plugin marketplace upgrade nowledge-community' \
  'codex plugin add nowledge-mem@nowledge-community') "$PLUGIN_LOG"

# agent-scripts#93: an SSH login shell on Windows has no ~/.local/bin on PATH, so
# claude is found there. `uname` is a stub; claude.exe is a stub, and the plain
# `claude` copy lets a non-Windows host find it by name. The same PATH with a
# Linux kernel must not look there.
SSH_BIN="$TMP_ROOT/ssh-bin"
mkdir -p "$SSH_BIN" "$HOME/.local/bin"
# Keep Windows shims next to their configuration files.
for tool in jq rg python3; do
  printf '#!/bin/bash\nexec %q "$@"\n' "$(command -v "$tool")" > "$SSH_BIN/$tool"
  chmod +x "$SSH_BIN/$tool"
done
cp "$BIN/claude" "$HOME/.local/bin/claude"
cp "$BIN/claude" "$HOME/.local/bin/claude.exe"
printf '#!/usr/bin/env bash\necho MINGW64_NT-10.0\n' > "$SSH_BIN/uname"
chmod +x "$SSH_BIN/uname"
: > "$PLUGIN_LOG"
PLUGIN_LOG="$PLUGIN_LOG" PATH="$SSH_BIN:/usr/bin:/bin" "$FIXTURE/update-plugins.sh" >/dev/null 2>&1
rg -Fx 'claude plugin update waza@waza' "$PLUGIN_LOG" >/dev/null
printf '#!/usr/bin/env bash\necho Linux\n' > "$SSH_BIN/uname"
: > "$PLUGIN_LOG"
PLUGIN_LOG="$PLUGIN_LOG" PATH="$SSH_BIN:/usr/bin:/bin" "$FIXTURE/update-plugins.sh" > "$STATE/linux.out" 2>&1
rg -F 'claude CLI not found' "$STATE/linux.out" >/dev/null
[ ! -s "$PLUGIN_LOG" ] || { echo "FAIL: claude ran from ~/.local/bin off Windows" >&2; exit 1; }
rm -r "$HOME/.local/bin"

# An unreadable inventory is reported, and no plugin is called "not installed".
cat > "$BIN/claude" <<'BASH'
#!/usr/bin/env bash
printf '%s\n' "claude $*" >> "$PLUGIN_LOG"
case "$*" in
  'plugin list --json')
    printf 'error: could not read plugin state\n' >&2
    exit 1
    ;;
  *) exit 0 ;;
esac
BASH
cat > "$BIN/codex" <<'BASH'
#!/usr/bin/env bash
printf '%s\n' "codex $*" >> "$PLUGIN_LOG"
case "$*" in
  'plugin list --json -c features.remote_plugin=false') printf 'not json at all\n' ;;
  *) exit 0 ;;
esac
BASH
chmod +x "$BIN/claude" "$BIN/codex"
: > "$PLUGIN_LOG"
PLUGIN_LOG="$PLUGIN_LOG" PATH="$BIN:$PATH" "$FIXTURE/update-plugins.sh" \
  > "$STATE/broken.out" 2> "$STATE/broken.err"
rg -F 'Claude plugin inventory failed' "$STATE/broken.err" >/dev/null
rg -F 'Codex plugin inventory returned invalid JSON' "$STATE/broken.err" >/dev/null
rg -q 'not installed' "$STATE/broken.out" \
  && { echo "FAIL: unreadable inventory reported plugins as not installed" >&2; exit 1; }
rg -q 'plugin update|plugin add' "$PLUGIN_LOG" \
  && { echo "FAIL: plugin refresh ran without a readable inventory" >&2; exit 1; }

# Missing CLIs are skipped, not fatal.
: > "$PLUGIN_LOG"
PLUGIN_LOG="$PLUGIN_LOG" PATH="$SSH_BIN:/usr/bin:/bin" "$FIXTURE/update-plugins.sh" \
  > "$STATE/nocli.out" 2>&1
rg -F 'claude CLI not found' "$STATE/nocli.out" >/dev/null
rg -F 'codex CLI not found' "$STATE/nocli.out" >/dev/null

# The nowledge-mem, ponytail, and eli5 lean patches run after plugin refresh when
# their hooks exist, and a failed patch is one warning, not a failed run.
mkdir -p "$HOME/.claude/hooks"
printf '%s\n' 'echo nowledge ran >> "$PLUGIN_LOG"' > "$HOME/.claude/hooks/nowledge-lean.sh"
printf '%s\n' 'echo ponytail ran >> "$PLUGIN_LOG"' > "$HOME/.claude/hooks/ponytail-lean.sh"
printf '%s\n' 'echo eli5 ran >> "$PLUGIN_LOG"' > "$HOME/.claude/hooks/eli5-lean.sh"
: > "$PLUGIN_LOG"
PLUGIN_LOG="$PLUGIN_LOG" PATH="$SSH_BIN:/usr/bin:/bin" "$FIXTURE/update-plugins.sh" \
  > "$STATE/lean.out" 2>&1
rg -Fx 'nowledge ran' "$PLUGIN_LOG" >/dev/null
rg -Fx 'ponytail ran' "$PLUGIN_LOG" >/dev/null
rg -Fx 'eli5 ran' "$PLUGIN_LOG" >/dev/null
rg -F 'nowledge: lean context patch applied' "$STATE/lean.out" >/dev/null
rg -F 'ponytail: lean context patch applied' "$STATE/lean.out" >/dev/null
rg -F 'eli5: lean context patch applied' "$STATE/lean.out" >/dev/null
printf '%s\n' 'echo anchor missing >&2; exit 1' > "$HOME/.claude/hooks/nowledge-lean.sh"
PLUGIN_LOG="$PLUGIN_LOG" PATH="$SSH_BIN:/usr/bin:/bin" "$FIXTURE/update-plugins.sh" \
  > "$STATE/lean2.out" 2> "$STATE/lean.err"
rg -F 'nowledge: lean context patch failed: anchor missing' "$STATE/lean.err" >/dev/null
rg -F 'ponytail: lean context patch applied' "$STATE/lean2.out" >/dev/null

# The Codex nowledge-mem patch sends one note at start and nothing on a prompt
# (a thread resume still passes), changes nothing on a second run, and
# NMEM_FULL_CONTEXT=1 restores the plugin's own output.
# A target that is not there is a warning, not a silent "applied": Pi has no
# extension file yet, and the opted-in Codex run has no plugin under its home.
PLUGIN_LOG="$PLUGIN_LOG" PATH="$SSH_BIN:/usr/bin:/bin" "$FIXTURE/update-plugins.sh" \
  > "$STATE/pimissing.out" 2> "$STATE/pimissing.err"
rg -F '!!!' "$STATE/pimissing.err" | rg -F 'Pi: not found' >/dev/null
rg -F 'Pi: not found' "$STATE/pimissing.out" \
  && { echo "FAIL: a missing Pi file was reported as info" >&2; exit 1; }
NOWLEDGE_LEAN_CODEX=1 CODEX_HOME="$STATE/no-codex" bash "$FIXTURE/nowledge-lean-codex-pi.sh" \
  | rg -F 'Codex: not found' >/dev/null
CODEX_HOOK="$HOME/.codex/plugins/cache/nowledge-community/nowledge-mem/9.9.9/hooks/nmem-context.py"
mkdir -p "${CODEX_HOOK%/*}"
cat > "$CODEX_HOOK" <<'PY'
import json, os, sys
PROMPT_ROUTING_GUIDANCE = "per prompt text"
def _write_hook_response(event, text):
    print(json.dumps({"event": event, "text": text}))
def main(payload):
    event_name = payload["hook_event_name"]
    resume_context = ""
    if "resume" in payload:
        resume_context = payload["resume"]
    if event_name == "UserPromptSubmit":
        guidance = PROMPT_ROUTING_GUIDANCE
    elif event_name == "SubagentStart":
        guidance = "subagent text"
    else:
        guidance = "full start text"
    _write_hook_response(event_name, guidance)
    return 0
main(json.loads(sys.stdin.read()))
PY
codex_hook() { printf '%s' "$1" | python3 "$CODEX_HOOK"; }
cp "$CODEX_HOOK" "$STATE/codex-hook.orig"
# The routine refresh leaves Codex alone even when the shell enables the patch.
NOWLEDGE_LEAN_CODEX=1 PLUGIN_LOG="$PLUGIN_LOG" PATH="$BIN:$PATH" "$FIXTURE/update-plugins.sh" \
  > "$STATE/codexskip.out" 2>&1
cmp -s "$CODEX_HOOK" "$STATE/codex-hook.orig" \
  || { echo "FAIL: routine refresh patched the Codex plugin" >&2; exit 1; }

if rg -Fx 'codex plugin add nowledge-mem@nowledge-community' "$PLUGIN_LOG"; then
  echo "FAIL: routine refresh reinstalled the Codex plugin" >&2
  exit 1
fi

# The manual upgrade reapplies the opted-in patch before the approval reminder.
NOWLEDGE_LEAN_CODEX=1 PLUGIN_LOG="$PLUGIN_LOG" PATH="$BIN:$PATH" \
  bash "$FIXTURE/update-codex-plugins.sh" nowledge-mem > "$STATE/manual.out"
rg -Fx 'codex plugin add nowledge-mem@nowledge-community' "$PLUGIN_LOG" >/dev/null
rg --crlf -Fx 'nowledge lean patch, Codex 9.9.9: patched' "$STATE/manual.out" >/dev/null
[ "$(tail -n 1 "$STATE/manual.out")" = 'Start Codex and use /hooks to review any hooks that need approval.' ]
if rg -F 'nowledge lean patch, Pi:' "$STATE/manual.out"; then
  echo "FAIL: manual Codex upgrade ran the Pi patch" >&2
  exit 1
fi
cp "$CODEX_HOOK" "$STATE/codex-hook.once"
NOWLEDGE_LEAN_CODEX=1 bash "$FIXTURE/nowledge-lean-codex-pi.sh" | rg --crlf -Fx 'nowledge lean patch, Codex 9.9.9: already patched' >/dev/null
cmp -s "$CODEX_HOOK" "$STATE/codex-hook.once" \
  || { echo "FAIL: second codex lean patch run changed the file" >&2; exit 1; }
codex_hook '{"hook_event_name":"SessionStart"}' | rg -F 'search first: nmem --json m search' >/dev/null
[ -z "$(codex_hook '{"hook_event_name":"UserPromptSubmit"}')" ] \
  || { echo "FAIL: lean Codex hook still adds text on a prompt" >&2; exit 1; }
codex_hook '{"hook_event_name":"UserPromptSubmit","resume":"thread context"}' | rg -F 'thread context' >/dev/null
codex_hook '{"hook_event_name":"SubagentStart"}' | rg -F 'subagent text' >/dev/null
printf '%s' '{"hook_event_name":"UserPromptSubmit"}' | NMEM_FULL_CONTEXT=1 python3 "$CODEX_HOOK" \
  | rg -F 'per prompt text' >/dev/null
printf '%s\n' 'print("upstream changed")' > "$CODEX_HOOK"
if NOWLEDGE_LEAN_CODEX=1 PLUGIN_LOG="$PLUGIN_LOG" PATH="$BIN:$PATH" \
    bash "$FIXTURE/update-codex-plugins.sh" nowledge-mem > "$STATE/codexlean.out" 2> "$STATE/codexlean.err"; then
  echo "FAIL: manual upgrade hid the patch failure" >&2
  exit 1
fi
rg -F 'anchor not found' "$STATE/codexlean.err" >/dev/null
rg -F 'Start Codex and use /hooks' "$STATE/codexlean.out" >/dev/null
[ "$(cat "$CODEX_HOOK")" = 'print("upstream changed")' ] \
  || { echo "FAIL: codex lean patch edited a file without its anchor" >&2; exit 1; }
# A name the inserted code uses is an anchor too: after a rename upstream the
# patch must exit 1 and write nothing, not raise NameError on every prompt.
for name in _write_hook_response resume_context; do
  sed "s/$name/${name}_renamed/g" "$STATE/codex-hook.orig" > "$CODEX_HOOK"
  cp "$CODEX_HOOK" "$STATE/codex-hook.renamed"
  if NOWLEDGE_LEAN_CODEX=1 bash "$FIXTURE/nowledge-lean-codex-pi.sh" > /dev/null 2> "$STATE/rename.err"; then
    echo "FAIL: codex lean patch ran after $name was renamed" >&2; exit 1
  fi
  rg -F 'anchor not found' "$STATE/rename.err" >/dev/null
  cmp -s "$CODEX_HOOK" "$STATE/codex-hook.renamed" \
    || { echo "FAIL: codex lean patch wrote after $name was renamed" >&2; exit 1; }
done

# The Pi nowledge-mem patch swaps the system-prompt bundle for the note, skips
# the nmem reads that fill it, and changes nothing on a second run. The fixture
# is TypeScript, so the test checks the text, not the behavior.
PI_EXT="$HOME/.pi/agent/npm/node_modules/nowledge-mem-pi/extensions/nowledge-mem.ts"
mkdir -p "${PI_EXT%/*}"
cat > "$PI_EXT" <<'TS'
async function refreshStartupContext(ctx: ExtensionContext): Promise<void> {
	const key = startupContextCacheKey(ctx);
}

async function appendMemoryContext(systemPrompt: string, ctx: ExtensionContext): Promise<string> {
	return `${systemPrompt}\n\nBUNDLE`;
}
TS
bash "$FIXTURE/nowledge-lean-codex-pi.sh" | rg --crlf -Fx 'nowledge lean patch, Pi: patched' >/dev/null
cp "$PI_EXT" "$STATE/pi-ext.once"
bash "$FIXTURE/nowledge-lean-codex-pi.sh" | rg --crlf -Fx 'nowledge lean patch, Pi: already patched' >/dev/null
cmp -s "$PI_EXT" "$STATE/pi-ext.once" \
  || { echo "FAIL: second pi lean patch run changed the file" >&2; exit 1; }
[ "$(rg -c 'NMEM_FULL_CONTEXT' "$PI_EXT")" = 2 ]
rg -F 'return systemPrompt + "\n\n" + "[Nowledge Mem] Memory is available.' "$PI_EXT" >/dev/null
printf '%s\n' 'export default function () {}' > "$PI_EXT"
PLUGIN_LOG="$PLUGIN_LOG" PATH="$SSH_BIN:/usr/bin:/bin" "$FIXTURE/update-plugins.sh" \
  > "$STATE/pilean.out" 2> "$STATE/pilean.err"
expected_pi_path="$PI_EXT"
if [[ $OSTYPE == msys ]]; then
  expected_pi_path="$(python3 -c 'import sys; print(sys.argv[1])' "$PI_EXT")"
  expected_pi_path="${expected_pi_path%$'\r'}"
fi
rg -F "nowledge-lean: anchor not found in $expected_pi_path; patch skipped" \
  "$STATE/pilean.err" >/dev/null
[ "$(cat "$PI_EXT")" = 'export default function () {}' ] \
  || { echo "FAIL: pi lean patch edited a file without its anchor" >&2; exit 1; }

# The agy and Pi ponytail lean patch adds disable-model-invocation: true to the
# four helper skills, is idempotent, and warns without editing on missing anchors.
for pt_root in "$HOME/.gemini/config/plugins/ponytail" "$HOME/.pi/agent/git/github.com/DietrichGebert/ponytail"; do
  for s in ponytail-gain ponytail-help ponytail-debt ponytail-audit; do
    mkdir -p "$pt_root/skills/$s"
    printf -- '---\nname: %s\ndescription: fixture\n---\nbody\n' "$s" > "$pt_root/skills/$s/SKILL.md"
  done
done
bash "$FIXTURE/ponytail-lean-agy-pi.sh" > "$STATE/pt1.out"
rg -Fx 'ponytail lean patch, agy: patched' "$STATE/pt1.out" >/dev/null
rg -Fx 'ponytail lean patch, Pi: patched' "$STATE/pt1.out" >/dev/null
for pt_root in "$HOME/.gemini/config/plugins/ponytail" "$HOME/.pi/agent/git/github.com/DietrichGebert/ponytail"; do
  for s in ponytail-gain ponytail-help ponytail-debt ponytail-audit; do
    rg -Fx 'disable-model-invocation: true' "$pt_root/skills/$s/SKILL.md" >/dev/null
  done
done
cp "$HOME/.gemini/config/plugins/ponytail/skills/ponytail-gain/SKILL.md" "$STATE/pt-gain.once"
bash "$FIXTURE/ponytail-lean-agy-pi.sh" > "$STATE/pt2.out"
rg -Fx 'ponytail lean patch, agy: already patched' "$STATE/pt2.out" >/dev/null
rg -Fx 'ponytail lean patch, Pi: already patched' "$STATE/pt2.out" >/dev/null
cmp -s "$HOME/.gemini/config/plugins/ponytail/skills/ponytail-gain/SKILL.md" "$STATE/pt-gain.once" \
  || { echo "FAIL: second ponytail lean patch run changed the file" >&2; exit 1; }
printf -- '---\nname: wrong\n---\nbody\n' > "$HOME/.gemini/config/plugins/ponytail/skills/ponytail-gain/SKILL.md"
PLUGIN_LOG="$PLUGIN_LOG" PATH="$SSH_BIN:/usr/bin:/bin" "$FIXTURE/update-plugins.sh" \
  > "$STATE/ptbad.out" 2> "$STATE/ptbad.err"
rg -F 'ponytail (agy, Pi): lean context patch failed:' "$STATE/ptbad.err" | rg -F 'anchor not found' >/dev/null

echo "update-plugins tests passed"
