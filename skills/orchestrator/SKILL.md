---
name: orchestrator
description: Turn on, turn off, test or inspect orchestrator mode for this profile (Opus orchestrates; Nemotron, Haiku and Sonnet do the work). Usage: on | off | status | test [full] | private | public | report [days] [all] | setup
argument-hint: on | off | status | test [full] | private | public | report [days] [all] | setup
disable-model-invocation: true
---

Run exactly this command with the Bash tool (timeout 600000 ms):

orq $ARGUMENTS

If `orq` is not found, run it with its full path inside this plugin: `${CLAUDE_PLUGIN_ROOT}/bin/orq $ARGUMENTS`.

Then:
- Show the user the result (for "report", "test" and "setup", as is; for the rest, in 1–3 lines), in the user's language.
- If the result says ON and includes rules: adopt them from now on in this session.
- If it says OFF: stop applying the orchestrator rules from now on.
- If "test" or "setup" shows ❌: explain each one in one line and what to do. Never try to fix the protected configuration yourself.
