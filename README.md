# baysoz-ownercanon

[![CI](https://github.com/yazilimbaysoz-svg/baysoz-ownercanon/actions/workflows/ci.yml/badge.svg)](https://github.com/yazilimbaysoz-svg/baysoz-ownercanon/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-3776AB)
![License](https://img.shields.io/badge/license-MIT-green)
![SARIF](https://img.shields.io/badge/output-SARIF%202.1.0-orange)

Offline CODEOWNERS conformance, coverage, and shadowing oracle with deterministic SARIF CI gates.

**Baysöz Labs** — baysozlabs@proton.me — https://github.com/yazilimbaysoz-svg

## Why

CODEOWNERS is a control plane for review routing, but failures are often silent: invalid owner tokens, unreachable rules shadowed by a later catch-all, patterns that match nothing, or files that nobody owns. `baysoz-ownercanon` checks those failure modes offline and emits deterministic text/JSON/SARIF for CI enforcement.

## Install

```bash
uv venv
uv pip install -e .
```

## Usage

```bash
baysoz-ownercanon --version
baysoz-ownercanon scan CODEOWNERS --root . --format text
baysoz-ownercanon scan CODEOWNERS --root . --format sarif --output ownercanon.sarif
```

### Real CLI output

```text
$ baysoz-ownercanon --version
baysoz-ownercanon 0.1.0 — Baysöz Labs <baysozlabs@proton.me>

$ baysoz-ownercanon scan .github/CODEOWNERS --root .
baysoz-ownercanon report
source: .github/CODEOWNERS
entries=3 owner_rules=3 negations=0 files=4 covered=4 unowned=0
findings=2 errors=0 warnings=1 notes=1
status: WARN
- [WARNING] OC310 line 3 pattern=docs/ :: Pattern matches no files in repository: docs/
- [NOTE] OC140 line 2 pattern=* :: Catch-all ownership rule detected; ensure this is intentional
```

## Architecture

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

- `parser.py` — strict CODEOWNERS parser (line-aware, comment/negation handling)
- `match.py` — conservative gitignore/CODEOWNERS pattern matcher (`*`, `**`, anchored/unanchored, dir rules)
- `rules.py` — deterministic conformance/coverage/shadowing rules
- `render.py` — text, JSON, SARIF 2.1.0 renderers
- `cli.py` — CI-friendly command and exit policy

## Rules

| ID | Severity | Meaning |
|---|---|---|
| OC100 | error | Invalid owner token (GitHub handle/team or email expected) |
| OC110 | error | Rule has no owners and is not a negation |
| OC120 | warning | Negated pattern declares owners |
| OC130 | warning | Duplicate pattern |
| OC140 | note | Catch-all ownership rule present |
| OC200 | warning | Rule shadowed by a later catch-all (dead rule) |
| OC300 | warning | Repository file has no CODEOWNERS match |
| OC310 | warning | Pattern matches no repository files |
| OC900 | error | Repository root not found |

Exit codes: `0` pass, `1` policy failure (configurable via `--fail-on`), `2` usage/input error.

## Development

```bash
uv venv
uv pip install -e .
uv pip install pytest ruff
uv run pytest -q
ruff check --select E,F,W,S,B .
```

## License

MIT — Copyright (c) 2026 Baysöz Labs <baysozlabs@proton.me>
