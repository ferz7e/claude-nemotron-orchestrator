# Troubleshooting

*[Leer en español](es/troubleshooting.md)*

Start with the self-test. It explains each failure and what to do about it:

```
/nemotron-orchestrator:orchestrator test
```

| Symptom | Cause / fix |
|---|---|
| `orq: command not found` | The plugin isn't enabled in this profile, or Claude Code wasn't reloaded. Run `/plugin` to check, then `/reload-plugins`. |
| Everything goes to Haiku | Run `status`. Usual causes: OpenCode is missing (`npm i -g opencode-ai`), `NVIDIA_API_KEY` is missing, or the folder is private. |
| `NEMOTRON_UNAVAILABLE: NVIDIA_API_KEY is missing` | Add `export NVIDIA_API_KEY="nvapi-..."` to `~/.zshrc` or `~/.bashrc`. The line must start with `export`. |
| `NEMOTRON_UNAVAILABLE (hung at startup)` | NVIDIA's API is slow or rate-limiting. Opus falls back to Haiku automatically. If it keeps happening, try again later. |
| `NEMO_REPO_HAS_CONFIG` | The folder, or a parent up to the repo root, has `opencode.json` or `.opencode/`. A project config could relax the worker's restrictions, so nemo refuses. This is by design. |
| `NEMO_BUSY` | Two workers are already running (across all profiles). Wait for one to finish. |
| `folder too broad` | You're in your home folder. `cd` into a project, or pass `--dir`. |
| Task ran "read-only" without asking | The folder has more than 20,000 files. Point `--dir` at a subfolder, or raise `NEMO_MAX_FILES`. |
| `🛑 BLOCKED by remote guard` on something harmless | It's a heuristic. Run the command yourself with `!` in Claude Code. If it's a clear false positive, please open an issue with the command. |
| Guard blocks everything | `python3` is missing or the guard crashed. It fails closed on purpose. Check `python3 --version`, then run `test`. |
| The model ids don't exist anymore | NVIDIA renames models. Run `opencode models nvidia` and set `NEMO_MODEL_FAST`, `NEMO_MODEL_CODE` and `NEMO_MODEL_HARD` in your shell. |

## Running the test suites (contributors)

```bash
bash tests/nemo.sh     # nemo with a fake OpenCode: no network, no tokens
bash tests/guard.sh    # guard: hundreds of blocked/allowed cases
```

If this plugin is already enabled in your Claude Code, its guard will block an agent from running `tests/guard.sh`, because the file contains push and deploy strings. Run it yourself with `!` or in a regular terminal.
