# Security policy

*[Leer en español](SECURITY.es.md)*

This plugin is a security layer, so bypasses matter.

**To report a vulnerability**, please use GitHub's **private vulnerability reporting** on this repository: *Security → Report a vulnerability*. Examples of vulnerabilities:
- a command that pushes, deploys or disables the guard without being blocked
- a way for the worker to escape its folder
- a way for the worker to read secrets

Do not open a public issue for bypasses.

Please include:
- the exact command or tool call
- your Claude Code and OpenCode versions
- your OS

Ordinary false positives, where something harmless gets blocked, can go in a normal issue.

Before reporting, read [docs/security.md](docs/security.md) for the threat model and the known limits.
