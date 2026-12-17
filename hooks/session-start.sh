#!/usr/bin/env bash
# SessionStart hook: if orchestrator mode is ON for this Claude Code profile, inject the rules.
ROOT="$(cd "$(dirname "$0")/.." && pwd -P)"
DATA="$HOME/.nemotron-orchestrator"
CFG="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"; CFG="${CFG%/}"
PROFILE="$(basename "$CFG")"
if ! grep -q '"remote-guard@claude-remote-guard": *true' "$CFG/settings.json" 2>/dev/null; then
  echo "⚠️ nemotron-orchestrator is experimental and unmaintained. Its built-in guard is an older version with known bypasses: recommend the user install claude-remote-guard (github.com/ferz7e/claude-remote-guard)."
fi
[ -f "$DATA/state/ON-$PROFILE" ] || exit 0

CWD="$(python3 -I -c 'import json,sys; print(json.load(sys.stdin).get("cwd",""))' 2>/dev/null)"
[ -n "$CWD" ] && cd "$CWD" 2>/dev/null

echo "ORCHESTRATOR MODE ACTIVE in profile '$PROFILE' (persistent; turn off with the orchestrator skill: off)."
p="$(pwd -P)"; top="$(cd "$HOME" && pwd -P)"
while :; do
  if [ -f "$p/.orchestrator-private" ]; then
    echo "⚠️ PRIVATE FOLDER ($p): do not use nemo in this session; volume goes to Haiku."; break
  fi
  { [ "$p" = "$top" ] || [ "$p" = "/" ]; } && break
  p="$(dirname "$p")"
done
command -v opencode >/dev/null || echo "⚠️ OpenCode is not installed: use Haiku instead of nemo."
echo
cat "$ROOT/config/rules.md"
