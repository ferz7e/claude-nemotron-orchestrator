# Changelog

## 0.1.1 (2026-12-16)

Final release: the project is archived.

- Marked as experimental and no longer maintained. The guard now lives on, improved, as [claude-remote-guard](https://github.com/ferz7e/claude-remote-guard).
- Session start warns when remote-guard is not installed.
- README: "Lessons learned" section, how it coexists with remote-guard, shorter usage.

## 0.1.0 (2026-12-13)

First public release.

- **Orchestrator mode per Claude Code profile.** Commands: `on`, `off`, `status` and `report`. The rules are injected at session start.
- **`nemo`** delegates tasks to NVIDIA Nemotron through OpenCode, using a restricted worker.
  - Works with or without git, using hidden snapshots.
  - Lists changed files and flags files that get executed.
  - Commands and options: `undo`, `--dir`, `--read-only` and `--continue`.
- **Remote guard.** A PreToolUse hook that fails closed. It blocks:
  - push and pull
  - deploys and publishing
  - remote HTTP writes
  - ssh and scp
  - cloud mutations
  - nested `claude` and `opencode` sessions
  - changes to its own configuration
- **Other commands:** privacy markers (`private`), self-test (`test` and `test full`) and a `setup` check.
