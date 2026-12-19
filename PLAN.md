# Plan — baysoz-ownercanon

**Baysöz Labs** (baysozlabs@proton.me)

## Scope

Deliver an offline CODEOWNERS conformance and coverage oracle with deterministic CI outputs.

## Delivered

- [x] Market research and architecture docs
- [x] CODEOWNERS parser with line-aware entries
- [x] Pattern matcher for anchored/unanchored/dir/`**` cases
- [x] Rule engine: invalid owner, missing owner, duplicate, shadowing, unowned file, stale pattern
- [x] Text/JSON/SARIF 2.1.0 renderers
- [x] CLI with explicit exit policy and brand metadata
- [x] Pytest suite covering parser/matcher/rules/CLI/renderers
- [x] Ruff + Semgrep clean
- [x] GitHub Actions CI
- [x] MIT license and README with real CLI output

## Next increments

- Optional GitHub API owner-existence verification mode (explicit opt-in, token required).
- CODEOWNERS location discovery (`.github/`, root, `docs/`).
- Ignore-file support for coverage scans.
- Rule suppression comments with audit trail.
- Baseline mode for incremental rollout in large repos.
