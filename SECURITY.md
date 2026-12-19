# Security Policy

**Baysöz Labs** — baysozlabs@proton.me

## Supported versions

| Version | Supported |
|---|---|
| 0.1.x | Yes |

## Reporting a vulnerability

Report security issues privately to **baysozlabs@proton.me**. Include:
- affected version/commit
- reproduction steps or proof of concept
- impact assessment

Do not open public issues for unpatched vulnerabilities.

## Security model

baysoz-ownercanon is an offline local analyzer:
- reads CODEOWNERS and repository file names
- performs no network calls
- executes no shell commands
- writes output only when `--output` is explicitly provided

## Hardening notes

- Input is treated as untrusted text.
- Repository traversal is deterministic and skips common VCS/vendor directories.
- CI enforces `ruff` security rules (`S`) and Semgrep default policy.
- No secrets are required or stored.
