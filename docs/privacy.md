# Privacy

*[Leer en español](es/privacy.md)*

> [!WARNING]
> **NVIDIA's free API tier may log and retain the prompts it receives.** Check NVIDIA's current terms at [build.nvidia.com](https://build.nvidia.com) before using this on anything sensitive.

## What leaves your machine

| Destination | What is sent | When |
|---|---|---|
| **NVIDIA** (via OpenCode) | The task text Opus writes, plus **the content of every file the worker reads** | Every `nemo` call |
| **Anthropic** | Your normal Claude Code conversation, including worker deliveries | Always (as with any Claude Code use) |

The worker **cannot** read `.env` files, keys, certificates, credentials, `secrets/` folders, SSH keys, kube config or Terraform state. It also cannot leave its folder. Everything else in that folder that it chooses to read **is sent to NVIDIA**.

## Keeping code away from Nemotron

Mark a project private:

```
/nemotron-orchestrator:orchestrator private
```

This creates `.orchestrator-private` at the repo root, or in the current folder when there is no git. It also adds the marker to `.git/info/exclude`, so it never gets committed. The marker applies to that folder **and everything below it**, in every Claude Code profile. In a private folder, nemo refuses to run (exit 3), and Opus sends the volume to Haiku, which stays within your Claude plan.

Only **you** can lift privacy: `rm <folder>/.orchestrator-private`. Agents are blocked from deleting the marker.

## Recommended policy for teams

- **Mark private, by default:** client code, code under NDA, anything with personal or health data, security-sensitive code (auth, payments, crypto), and repos with secrets committed in the history.
- **Probably fine:** open-source work, personal projects, internal tooling with nothing sensitive in it, docs.
- If your company has a policy on sending code to third-party AI providers, it applies to NVIDIA here, separately from Anthropic.

## Local data

`~/.nemotron-orchestrator/` (mode 700) contains:
- `logs/`: raw worker output, including excerpts of files it read. Deleted after 7 days.
- `snapshots/`: before/after copies of the folders the worker edited. Deleted after 7 days.
- `metrics.jsonl`: folder name, level, model, session id, tokens, duration and verdicts. No code and no task text.

Delete it all at any time with `rm -rf ~/.nemotron-orchestrator`.
