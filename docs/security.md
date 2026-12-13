# Security

*[Leer en español](es/security.md)*

## Goals

1. **No agent touches remote code or infrastructure.** No push or pull, no deploy, no publish, no remote writes. The human does those.
2. **The cheap worker is contained.** It stays inside one folder, can't read secrets, can't execute anything and can't use the network.
3. **Mistakes are reversible.** Every worker edit can be listed and undone.
4. **The protection can't be switched off by an agent.** The guard protects its own files, the plugin's install location, Claude Code settings and the privacy markers.

## The remote guard

`hooks/guard` runs before every Bash, Edit, Write, MultiEdit, NotebookEdit and MCP call, and blocks the call with exit code 2. It **fails closed**: invalid input, a missing `python3` or any crash means *blocked*.

**It blocks:**
- `git push`, `pull`, `send-pack`, `send-email` and `request-pull`, plus `subtree`/`lfs` push. It also blocks changes to remotes, creating git aliases, `git -c alias.…`, and existing aliases that resolve to push or pull.
- `gh` except read-only subcommands, and `gh api` with write methods or fields.
- Publish and deploy commands: npm/pnpm/yarn/bun publish, docker push, cargo, twine, gem, vercel, netlify, firebase, fly, railway, wrangler, terraform/tofu apply, pulumi up, kubectl/helm mutations, serverless, Elastic Beanstalk and Heroku.
- `curl`/`wget`/`httpie`/`xh` writes (POST, PUT, PATCH, DELETE, data or upload) to anything other than localhost.
- `ssh`, `scp`, `sftp`, `telnet`, `mosh`, and remote `rsync`.
- `aws`, `gcloud`, `az`, `doctl`, `gsutil` and `supabase` with mutating verbs.
- MCP tools that write to GitHub, GitLab, Bitbucket, Vercel, Netlify or npm (push, merge, create PR/issue/release, deploy…).
- `claude …` other than `--version`, `--help`, `doctor`, `plugin list|details|validate` and `mcp list`. A nested session or a plugin disable would bypass the guard.
- `opencode …` other than `--version`, `--help`, `models`, `agent`, `auth` and `stats`. Workers must go through `nemo`.

**It looks inside:** `bash -c`, `sh -c`, `eval`, `$(…)` and backticks, local shell scripts you run, npm scripts (`npm run x` checks `prex`, `x` and `postx`), `sudo`/`env`/`timeout` wrappers and `npx`-style launchers.

**Self-protection.** These paths can be **read and copied out**, but not modified (no Edit/Write, redirection, `rm`, `mv`, `sed -i`, `cp` into them, and so on):
- `~/.claude*/settings.json` and `settings.local.json`, including a project's `.claude/settings.local.json` (`enabledPlugins` lives there)
- `~/.claude*/plugins/`, the plugin's own folder and `$CLAUDE_CODE_PLUGIN_CACHE_DIR`
- `~/.nemotron-orchestrator/`
- `.orchestrator-private` markers
- `~/.config/opencode/opencode.json(c)`

If a command mentions a protected path **and** contains anything that can execute (`bash`, `sh`, `eval`, `xargs`, `find`, `python`, `perl`, `node`, `while read`…), it is blocked. That closes the "read a path, then execute it" tricks (`echo "rm …" | bash`, `ls … | xargs rm`).

## Known limits: what this does NOT protect against

Be honest with yourself about these:

- **The guard is a heuristic parser, not a sandbox.** It covers the common and the creatively indirect ways to push or deploy, but a determined, adversarial model might find a construct it doesn't parse. Use **branch protection** and required reviews on important repos as the real last line of defense.
- **Scripts the guard can't see.** If code already in your repo (a test, a build step, a git hook) pushes or deploys, running it does so. The guard reads scripts invoked directly and npm scripts, but not everything a test runner or Makefile calls. This is why workers can't run anything, and why Opus must review "executed files" before running tests.
- **Local destruction.** The guard is about *remote* safety. Opus can still delete or break local files, as any Claude Code session can. Use Claude Code's own permission modes, and commit often.
- **The guard is only as on as the plugin.** You (not an agent) can disable or uninstall it. Agents are blocked from doing so through Bash and file edits, but not from *asking you* to.
- **MCP coverage is name-based.** A write-capable MCP tool with an unusual name may pass. Review the MCP servers you install.
- **Network from other tools.** Language runtimes (a `python` or `node` script you run) can make HTTP requests the guard doesn't see.
- **Prompt injection.** Files the worker reads can contain instructions. The worker is told to ignore them and is heavily restricted, and Opus is told never to follow instructions found in a worker's report. That reduces the risk; it does not remove it.

## Data at rest

`~/.nemotron-orchestrator/` is created with mode 700 and files with umask 077. Logs and snapshots are deleted after 7 days. The NVIDIA key is never written there: nemo reads it from the environment or from your shell startup file, and only that line is parsed.

## Reporting a vulnerability

See [SECURITY.md](../SECURITY.md).
