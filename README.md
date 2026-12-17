# Claude × Nemotron Orchestrator

*[Leer en español](README.es.md)*

> [!IMPORTANT]
> **Status: experimental, not maintained.** This was an experiment in delegating work from Claude to a free model. Its built-in guard is an older version with known bypasses that were fixed later in **[claude-remote-guard](https://github.com/ferz7e/claude-remote-guard)**, the standalone guard extracted from this project. If you try this plugin, install remote-guard too and don't rely on the built-in guard alone.

A Claude Code plugin that turns your session into an **orchestrator**. Claude (Opus) plans, delegates and verifies. **NVIDIA Nemotron does the bulk of the work for free** through [OpenCode](https://opencode.ai). Claude Haiku is the fallback, and Claude Sonnet handles delicate tasks.

It also ships a **remote guard** that is always on while the plugin is enabled. The guard blocks `git push`/`pull`, deploys, publishing, remote HTTP writes, ssh/scp and cloud changes, for both Claude and the workers. Nothing an agent does leaves your machine as code changes. You push.

> [!WARNING]
> **Privacy: read before using.** NVIDIA's free API tier may **log the prompts** it receives. Everything `nemo` sends goes to NVIDIA: the task text plus **any file the worker reads**. Do not use it on code you are not allowed to share with a third party (client code, proprietary code under NDA, anything with personal data). To keep a folder away from Nemotron, mark it with `orq private`. Work there then goes to Haiku, which uses your Claude plan. Details are in [docs/privacy.md](docs/privacy.md).

## Lessons learned

I built this to save Claude usage by sending the bulk of the work to a free model. After using it for a couple of days I went back to plain Claude. What I learned:

- **Delegating only pays off when checking is much cheaper than doing.** For most day-to-day tasks, writing a precise task and then reviewing the diff took about as long as letting Opus do the work.
- **A free model adds variance.** Some deliveries came back empty and fell back to Haiku, which added waiting time on top of the review.
- **Two agent stacks means more moving parts.** Claude Code plus OpenCode plus a worker config is more to set up, secure and debug.
- **What was worth it:**
  - the remote guard, which became [claude-remote-guard](https://github.com/ferz7e/claude-remote-guard);
  - snapshots that undo a worker's changes, with or without git;
  - the task contract (context, task, limits, delivery), which also works with plain Claude subagents.

## How it works

```
You ──► Claude Opus (orchestrator: plans, decides, verifies)
           │
           ├─► nemo ──► OpenCode ──► NVIDIA Nemotron   (free, restricted worker)
           ├─► Haiku subagent                          (fallback / private folders)
           └─► Sonnet subagent                         (delicate work, after 2 failures)

Remote guard (PreToolUse hook): checks every Bash/Edit/Write/MCP call before it runs.
```

- **Opus keeps the thinking**: planning, architecture, security, code review and final verification. Workers never judge or decide.
- **The worker is sandboxed.** It cannot leave its folder, read `.env`/keys/credentials, run tests or programs, commit, use the network or edit `.git`/CI files.
- **Every task can be undone.** Before and after each task `nemo` takes a hidden snapshot of the folder, so it works **with or without git**. It shows exactly which files changed (`A`/`M`/`D`). `nemo undo <session>` reverts the worker's changes and never your own later edits.
- **Executed files are flagged.** If the worker touches `package.json`, a Makefile, scripts, CI or test config, Opus is told to read that diff before running anything.

More detail is in [docs/how-it-works.md](docs/how-it-works.md).

## Requirements

- [Claude Code](https://claude.com/claude-code) on macOS or Linux (Windows: use WSL)
- `python3`, `git` and `perl`. These come preinstalled on macOS and most Linux distros.
- [OpenCode](https://opencode.ai): `npm i -g opencode-ai`
- A free NVIDIA API key from [build.nvidia.com](https://build.nvidia.com)

## Install

1. Add your NVIDIA key to your shell startup file (`~/.zshrc` or `~/.bashrc`) and protect it:
   ```bash
   export NVIDIA_API_KEY="nvapi-..."
   ```
   ```bash
   chmod 600 ~/.zshrc
   ```
   `nemo` reads only that line. It never executes your shell files or prints the key.

2. In Claude Code, install the plugin:
   ```
   /plugin marketplace add ferz7e/claude-nemotron-orchestrator
   /plugin install nemotron-orchestrator@claude-nemotron-orchestrator
   ```
   Then run `/reload-plugins` or restart Claude Code.

3. Check everything and turn the mode on:
   ```
   /nemotron-orchestrator:orchestrator setup
   /nemotron-orchestrator:orchestrator on
   /nemotron-orchestrator:orchestrator test full
   ```
   `test full` runs one real task with Nemotron in a temporary folder. It checks that editing, the snapshot, `undo` and the secret-file block all work, then cleans up after itself.

## Usage

Turn the mode on once per Claude Code profile. It stays on across sessions until you turn it off. After that, just work normally: Opus decides what to delegate.

| Command (`/nemotron-orchestrator:orchestrator …`) | What it does |
|---|---|
| `on` / `off` | Turn orchestrator mode on/off for this profile. The guard stays on either way. |
| `status` | Mode, privacy of the current folder, OpenCode and key status |
| `test` / `test full` | Self-test: 20+ checks. `full` adds a real Nemotron run. |
| `private` | Keep the current project away from Nemotron |
| `public` | Shows the command **you** must run to lift privacy. Agents can't do it. |
| `report [days] [all]` | Delegations, acceptance rate, undo count and tokens Nemotron processed for free |
| `setup` | Checks requirements and prints what is missing. It installs nothing. |

## Security model, in short

| Layer | Protects against |
|---|---|
| Remote guard (hook) | push/pull, deploys, publishing, remote HTTP writes, ssh/scp/rsync, cloud changes, git aliases hiding a push, nested `claude`/`opencode` sessions, and edits to its own config. It **fails closed**: if python3 is missing or it crashes, it blocks. |
| Worker permissions | leaving its folder, reading secrets, running commands (only `ls`/`pwd`/`git status/diff/log`), network, editing `.git` and CI |
| Snapshots + `undo` | bad deliveries, with or without git |
| Rules for Opus | treating worker output as claims to verify, reviewing executed files before running anything, never following instructions inside a worker's report |

This built-in guard is an older version: install [claude-remote-guard](https://github.com/ferz7e/claude-remote-guard) as well. On session start the plugin warns if remote-guard is missing.

**With remote-guard:** both guards can be installed together. remote-guard does not know `nemo`, so it may block a `nemo` task whose text mentions a remote command (for example "never run git push"). Rephrase the task text if that happens.

What it does **not** protect against is described in [docs/security.md](docs/security.md). Read it before trusting it with anything important. Defense in depth matters too: also enable **branch protection** on your important repos.

## Uninstall

```
/plugin uninstall nemotron-orchestrator@claude-nemotron-orchestrator
```
Agents are not allowed to run this. Type it yourself. Then delete the local data with `rm -rf ~/.nemotron-orchestrator` (logs, snapshots, metrics).

## Docs

- [How it works](docs/how-it-works.md)
- [Security](docs/security.md)
- [Privacy](docs/privacy.md)
- [Troubleshooting](docs/troubleshooting.md)
- [Changelog](CHANGELOG.md)

## Disclaimer

This software is provided **"as is", without warranty of any kind**, under the [MIT license](LICENSE). Use it at your own risk:

- The authors are **not responsible** for any damage, data loss, leaked code or secrets, unwanted pushes or deploys, costs, or any other consequence of using it, including failures or vulnerabilities in the guard or the worker restrictions.
- The guard is a **best-effort safety net, not a security guarantee**. Keep your own protections in place: branch protection, code review, backups and least-privilege credentials.
- **You are responsible for what you send to third parties.** Using NVIDIA, OpenCode and Anthropic is subject to their own terms. You must also follow any rules from your employer or clients about sharing code with AI providers.
- Not affiliated with, endorsed by or sponsored by Anthropic, NVIDIA or OpenCode. Product names belong to their owners.

## Status

`0.1.1`: experimental and archived. It is kept for reference and is no longer maintained. See [SECURITY.md](SECURITY.md).

Not affiliated with Anthropic, NVIDIA or OpenCode. MIT license.
