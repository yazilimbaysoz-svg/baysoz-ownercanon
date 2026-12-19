# Architecture — baysoz-ownercanon

**Baysöz Labs** — baysozlabs@proton.me

## Overview

`baysoz-ownercanon` is a single-process offline CLI/library that evaluates CODEOWNERS files against conformance rules and optional repository coverage.

```text
CODEOWNERS text/file  +  optional repo root
              |                 |
              v                 v
          parser.py        rules._collect_repo_files()
              |                 |
              +------> rules.analyze_text() <------+
                               |
                               v
                        AnalysisResult
                     (entries, findings, stats)
                               |
                +--------------+---------------+
                |              |               |
            render_text   render_json    render_sarif
                \              |               /
                 \             |              /
                        cli.py (exit policy)
```

## Modules

### `model.py`
Defines immutable data structures:
- `OwnerEntry`: parsed rule (line, pattern, owners, negation).
- `Finding`: deterministic rule finding with severity/rule/message/evidence.
- `AnalysisResult`: entries + findings + stats + `ok` property.

### `parser.py`
Line-aware CODEOWNERS parser. Preserves source line numbers, ignores blank/comment lines, strips simple inline comments, records negation and owner tokens.

### `match.py`
Conservative CODEOWNERS/gitignore-style matcher:
- basename globs (`*.py`)
- anchored patterns (`/docs/`, or any pattern containing `/`)
- unanchored name matching
- directory rules (`dir/` matches descendants)
- `**` segment matching with bounded backtracking.

The matcher is deterministic and has no filesystem side effects.

### `rules.py`
Produces findings:
- `OC100` invalid owner token (GitHub user/team or email shape)
- `OC110` missing owners
- `OC120` negation with owners
- `OC130` duplicate pattern
- `OC140` catch-all note
- `OC200` dead rule shadowed by later catch-all (last-match-wins)
- `OC300` unowned file in repository
- `OC310` stale pattern matching no files
- `OC900` missing repo root

Also provides `resolve_owner()` which implements last-match-wins resolution.

### `render.py`
Renders deterministic outputs:
- text: human/CI log report
- JSON: machine-readable payload with tool metadata
- SARIF 2.1.0: code-scanning compatible results with rule catalog

### `cli.py`
`baysoz-ownercanon scan CODEOWNERS --root . --format sarif --fail-on warning`
Exit policy: 0 pass, 1 policy failure, 2 input/usage error.

## Determinism

- Files are walked in sorted order.
- Findings are sorted by severity, line, rule id, message.
- SARIF rules/results are emitted in stable order.
- No network, no timestamps, no random IDs.

## Security posture

- No shell execution.
- No network access.
- No deserialization of untrusted binary formats; reads plain UTF-8 text.
- Path walking skips common VCS/vendor dirs (`.git`, `node_modules`, `.venv`, etc.).
- Semgrep and ruff security rules run in CI.
