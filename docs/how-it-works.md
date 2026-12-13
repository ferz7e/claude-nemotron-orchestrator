# How it works

*[Leer en español](es/how-it-works.md)*

## Pieces

| File | Role |
|---|---|
| `hooks/session-start.sh` | On session start, if the mode is ON for this profile, injects `config/rules.md` into Claude's context |
| `hooks/guard` → `lib/guard.py` | PreToolUse hook: checks every Bash/Edit/Write/MCP call before it runs (exit 2 = blocked) |
| `bin/nemo` | Sends one task to Nemotron through OpenCode with the restricted `worker` agent |
| `bin/orq` | on/off, status, test, privacy, report, setup |
| `config/rules.md` | The orchestrator's operating rules (what to delegate, how to verify, escalation) |
| `config/worker.json` | OpenCode config for the worker: model access and **permissions** |
| `skills/orchestrator/SKILL.md` | The `/nemotron-orchestrator:orchestrator` command |

Claude Code puts the plugin's `bin/` on the PATH, so Claude calls `nemo` and `orq` directly. Local state lives in `~/.nemotron-orchestrator/` (mode 700):

```
state/ON-<profile>     mode flags
logs/                  raw worker output (7 days)
snapshots/             hidden snapshot stores (7 days)
metrics.jsonl          one line per delegation, verdict and undo
```

## The orchestration loop

1. **Plan.** Opus writes a short plan. It asks for approval only if something is irreversible or ambiguous.
2. **Delegate.** Each task goes through a contract the worker can't skip:
   ```
   nemo code <<'EOF'
   CONTEXT: paths, stack, decisions already made
   TASK: concrete steps
   LIMITS: what not to touch or decide
   DELIVERY: exact short format
   EOF
   ```
   Levels: `fast` (mechanical), `code` (scoped code, tests), `hard` (the hardest work still worth delegating).
3. **Verify.** The worker's report is treated as *claims*. Opus checks them against nemo's changed-files list and the diff, then runs tests itself.
4. **Rate.** `nemo rate <session> good|bad|haiku|sonnet` feeds `report`.
5. **Escalate.** A bad delivery gets one retry with `--continue`. If it fails again, Opus runs `nemo undo` and hands the task to Sonnet.

Opus never launches Opus subagents. Deep reasoning stays in the main session, and workers receive already-made decisions.

## nemo in detail

```
nemo <fast|code|hard> [--dir <folder>] [--read-only] [--continue <session>]
nemo rate <session> <good|bad|haiku|sonnet>
nemo undo <session>
```

- **Folder.** The worker works in `--dir` (default: the current folder) and cannot leave it (`external_directory: deny`). nemo refuses `/` and your home folder.
- **Snapshots.** Before and after the task, nemo records the folder's state in a hidden git store under `~/.nemotron-orchestrator/snapshots/`. Your project is never touched, and no `.git` is created in it. Nested git repos are snapshotted separately. `node_modules`, build outputs, `.env*` and key files are excluded.
- **Undo.** `nemo undo` restores only the files whose current content is still exactly what the worker left. If you edited a file afterwards, it is left alone and reported.
- **Large folders.** Folders with more than 20,000 files (`NEMO_MAX_FILES`) run read-only automatically. To edit, point `--dir` at a subfolder.
- **Parallelism.** At most 2 workers run at once across all profiles. A third call gets `NEMO_BUSY`.
- **Time.** The budget is 540 s (`NEMO_TIMEOUT`), under Claude Code's 600 s Bash limit. If OpenCode prints nothing for 45 s, nemo retries once.
- **Models.** Override them with `NEMO_MODEL_FAST`, `NEMO_MODEL_CODE` and `NEMO_MODEL_HARD`. Use OpenCode model ids, for example `nvidia/nvidia/nemotron-...`.

### Exit codes

| Code | Output | Orchestrator does |
|---|---|---|
| 0 | `NEMO_OK` | verify |
| 1 | usage error | fix the command |
| 2 | `NEMOTRON_UNAVAILABLE` | same task with Haiku |
| 3 | `NEMO_PRIVATE` | Haiku for the session |
| 4 | `NEMO_REPO_HAS_CONFIG` | Haiku (the folder has its own OpenCode config, which could override the worker's restrictions) |
| 5 | `NEMO_BUSY` | wait, relaunch |

## The worker's permissions (`config/worker.json`)

OpenCode applies the **last matching rule**, so the deny rules are listed after the allow rules.

- **bash:** everything denied except `ls`, `pwd`, `git status`, `git diff` and `git log`. Even those are denied with redirections, pipes, `;`, `&`, `$(…)`, absolute paths, `..`, `--output`, `--ext-diff`, `--textconv`, `--no-index` or `-c`.
- **read:** denied for `.env*` (except `.example`/`.sample`/`.template`), keys, certificates, credentials, `secrets/`, SSH keys, kube config and Terraform state.
- **edit:** denied for `.git`, CI (`.github`, `.gitlab-ci.yml`), `.husky`, `.claude`, `.opencode`, OpenCode config, the privacy marker, env files and secrets.
- **Network and delegation:** `webfetch`, `websearch`, `task`, `skill`, `question` and `external_directory` are all denied.

The worker runs with `opencode run --pure`, and its config is passed through `OPENCODE_CONFIG_CONTENT`. Your own OpenCode plugins and config do not apply to it.
