# Market Research — baysoz-ownercanon

**Product:** baysoz-ownercanon  
**Vendor:** Baysöz Labs (baysozlabs@proton.me)  
**Category:** DevOps platform / repository governance / CI policy gate  
**Date:** 2026-12-19

## Problem

`CODEOWNERS` is GitHub's native mechanism for routing reviews and declaring ownership. In practice it fails silently:

- Invalid owner handles or malformed team names are easy to merge and only discovered when review routing breaks.
- CODEOWNERS uses last-match-wins semantics. A late catch-all (`*`) can silently shadow earlier specific rules, leaving teams thinking they own paths they do not.
- Stale patterns accumulate after refactors; rules point at paths that no longer exist.
- New files land without ownership, creating invisible review gaps.
- Existing tools either focus on syntax validation only, require GitHub API tokens, or do not produce deterministic CI/security artifacts (SARIF) for policy gates.

For platform engineering teams managing many repos, this is a governance footgun: the file exists, CI is green, but ownership is wrong.

## Ecosystem scan (2026-12-19)

Observed adjacent projects:

- `mszostok/codeowners-validator` (Go) — popular validator; strong checks but primarily GitHub-API oriented for owner validity and not positioned as a deterministic offline SARIF policy oracle for shadowing/coverage drift.
- `hmarr/codeowners` (Go) — matching/lookup library/CLI; useful but not a conformance/coverage audit gate.
- `multimediallc/codeowners-plus` — alternative semantics for monorepos; different problem.
- `gitlab-codeowners` validators — GitLab-specific.

Gap: a small, offline, deterministic CODEOWNERS oracle that models last-match-wins shadowing, repo coverage, stale rules, and emits SARIF 2.1.0 for CI code-scanning/policy gates without tokens or network calls.

## Target users

- Platform engineering teams enforcing review ownership across fleets of repos.
- Security/compliance teams requiring auditable ownership evidence.
- Monorepo maintainers who need to detect dead/shadowed ownership rules during refactors.
- CI maintainers who want a deterministic gate (no GitHub API flakiness, no secrets).

## Why this is non-trivial

- Correctness depends on CODEOWNERS/gitignore-like matching semantics (anchoring, `**`, directory rules, unanchored basenames).
- Last-match-wins means "rule exists" is not enough; shadowing analysis must reason about later rules.
- Coverage analysis must walk repos deterministically and avoid noisy/vendor directories while still reporting real gaps.
- CI use requires stable ordering, stable exit codes, machine-readable SARIF, and no network dependency.

## Differentiation

- Offline and deterministic: no GitHub token, no API calls, stable output.
- Coverage-aware: checks repository files against effective ownership.
- Shadowing-aware: detects dead rules hidden by later catch-all rules.
- SARIF 2.1.0 output: plugs into GitHub code scanning / policy pipelines.
- Zero heavy services: pure Python 3.11+, stdlib only.

## Risks

- CODEOWNERS pattern semantics have edge cases; matcher is intentionally conservative and documented.
- Full owner existence validation requires GitHub API; this tool validates owner token shape offline and leaves remote existence checks to API-capable tools.
- Large repos can have many unowned files; `--no-unowned` and `--fail-on` provide policy control.

## Success criteria

- Detects invalid owners, missing owners, duplicates, shadowed rules, unowned files, and stale patterns.
- Produces deterministic text/JSON/SARIF outputs.
- Runs in CI with zero network dependencies.
- Passes pytest, ruff (E,F,W,S,B), and Semgrep default rules with zero findings.
