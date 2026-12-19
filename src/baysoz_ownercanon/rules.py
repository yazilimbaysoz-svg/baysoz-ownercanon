"""Baysöz Labs (baysozlabs@proton.me) — baysoz-ownercanon."""

from __future__ import annotations

import re
from pathlib import Path

from .match import matches, normalize_path
from .model import AnalysisResult, Finding, OwnerEntry
from .parser import parse_codeowners

OWNER_RE = re.compile(
    r"^(?:"
    r"@[A-Za-z0-9](?:[A-Za-z0-9-]{0,38}[A-Za-z0-9])?"  # @user
    r"(?:/[A-Za-z0-9_.-]+)?"  # /team
    r"|"
    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"  # email
    r")$"
)

# A safer, explicit check: @org/team or @user
GH_OWNER_RE = re.compile(r"^@[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})?(?:/[A-Za-z0-9_.-]+)?$")
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def _is_valid_owner(token: str) -> bool:
    return bool(GH_OWNER_RE.match(token) or EMAIL_RE.match(token))


def _collect_repo_files(root: Path) -> list[str]:
    files: list[str] = []
    # skip common noise; deterministic sort
    skip_dirs = {".git", ".hg", ".svn", ".venv", "venv", "__pycache__", "node_modules"}
    for p in sorted(root.rglob("*")):
        try:
            rel = p.relative_to(root)
        except ValueError:
            continue
        if any(part in skip_dirs for part in rel.parts):
            continue
        if p.is_file():
            files.append(normalize_path(rel.as_posix()))
    return files


def analyze_text(
    text: str,
    *,
    repo_root: str | Path | None = None,
    source: str = "CODEOWNERS",
    include_unowned: bool = True,
) -> AnalysisResult:
    entries, parse_errors = parse_codeowners(text)
    findings: list[Finding] = []

    for err in parse_errors:
        findings.append(
            Finding(
                rule_id="OC001",
                severity="error",
                message=str(err.get("message", "parse error")),
                line=int(err["line"]) if "line" in err else None,
                evidence={"raw": err.get("raw", "")},
            )
        )

    seen_patterns: dict[str, int] = {}
    for e in entries:
        # OC100: invalid/malformed owner token
        for owner in e.owners:
            if not _is_valid_owner(owner):
                findings.append(
                    Finding(
                        rule_id="OC100",
                        severity="error",
                        message=f"Invalid owner token: {owner!r}",
                        line=e.line,
                        pattern=e.pattern,
                        evidence={"owner": owner, "raw": e.raw},
                    )
                )

        # OC110: empty owners (not a negation)
        if not e.owners and not e.negated:
            findings.append(
                Finding(
                    rule_id="OC110",
                    severity="error",
                    message=(
                        "Rule has no owners (unowned pattern); add an owner or use '!' "
                        "negation intentionally"
                    ),
                    line=e.line,
                    pattern=e.pattern,
                    evidence={"raw": e.raw},
                )
            )

        # OC120: negation with owners is suspicious
        if e.negated and e.owners:
            findings.append(
                Finding(
                    rule_id="OC120",
                    severity="warning",
                    message=(
                        "Negated pattern declares owners; negation is typically used to "
                        "clear ownership"
                    ),
                    line=e.line,
                    pattern=e.pattern,
                    evidence={"owners": list(e.owners), "raw": e.raw},
                )
            )

        # OC130: duplicate pattern
        key = e.pattern
        if key in seen_patterns:
            findings.append(
                Finding(
                    rule_id="OC130",
                    severity="warning",
                    message=f"Duplicate pattern {key!r} (first seen at line {seen_patterns[key]})",
                    line=e.line,
                    pattern=e.pattern,
                    evidence={"first_line": seen_patterns[key], "raw": e.raw},
                )
            )
        else:
            seen_patterns[key] = e.line

        # OC140: broad wildcard rule
        if e.pattern in ("*", "**/*") and e.owners:
            # not an error; informational warning only when it's the only rule? keep as note.
            findings.append(
                Finding(
                    rule_id="OC140",
                    severity="note",
                    message="Catch-all ownership rule detected; ensure this is intentional",
                    line=e.line,
                    pattern=e.pattern,
                    evidence={"owners": list(e.owners)},
                )
            )

    # OC200: unreachable/shadowed rules (CODEOWNERS is last-match-wins).
    # Conservative: flag only when a terminal catch-all makes earlier rules dead.
    _detect_shadowed(entries, findings)

    files: list[str] = []
    unowned: list[str] = []
    covered: list[str] = []
    if repo_root is not None:
        root = Path(repo_root)
        if root.exists():
            files = _collect_repo_files(root)
            for f in files:
                owner = resolve_owner(entries, f)
                if owner is None:
                    unowned.append(f)
                else:
                    covered.append(f)
            if include_unowned:
                # Unowned files are real review-routing gaps; report deterministically.
                for f in unowned:
                    findings.append(
                        Finding(
                            rule_id="OC300",
                            severity="warning",
                            message=f"File has no CODEOWNERS match: {f}",
                            line=None,
                            pattern=None,
                            evidence={"path": f},
                        )
                    )
            # OC310: pattern matches nothing
            for e in entries:
                if e.negated:
                    continue
                if not any(matches(e.pattern, f) for f in files):
                    findings.append(
                        Finding(
                            rule_id="OC310",
                            severity="warning",
                            message=f"Pattern matches no files in repository: {e.pattern}",
                            line=e.line,
                            pattern=e.pattern,
                            evidence={"raw": e.raw},
                        )
                    )
        else:
            findings.append(
                Finding(
                    rule_id="OC900",
                    severity="error",
                    message=f"Repository root not found: {root}",
                    line=None,
                    pattern=None,
                    evidence={"root": str(root)},
                )
            )

    # Deterministic sort
    findings.sort(key=lambda f: f.sort_key())

    stats = {
        "source": source,
        "entry_count": len(entries),
        "owner_rule_count": sum(1 for e in entries if e.owners and not e.negated),
        "negation_count": sum(1 for e in entries if e.negated),
        "file_count": len(files),
        "covered_count": len(covered),
        "unowned_count": len(unowned),
        "error_count": sum(1 for f in findings if f.severity == "error"),
        "warning_count": sum(1 for f in findings if f.severity == "warning"),
        "note_count": sum(1 for f in findings if f.severity == "note"),
    }
    return AnalysisResult(entries=entries, findings=findings, stats=stats)


def resolve_owner(entries: list[OwnerEntry], path: str) -> OwnerEntry | None:
    """Return the last matching entry (GitHub CODEOWNERS last-match-wins)."""
    winner: OwnerEntry | None = None
    for e in entries:
        if matches(e.pattern, path):
            winner = e
    if winner is None:
        return None
    if winner.negated or not winner.owners:
        return None
    return winner


def _detect_shadowed(entries: list[OwnerEntry], findings: list[Finding]) -> None:
    # Conservative shadowing detection:
    # Only flag when a catch-all ('*' or '**/*') is the LAST rule, which makes all
    # earlier non-negated rules dead because CODEOWNERS is last-match-wins.
    # If rules exist after the catch-all, they may intentionally re-specialize; we avoid
    # false positives in that case.
    last_catchall: OwnerEntry | None = None
    for e in entries:
        if e.pattern in ("*", "**/*"):
            last_catchall = e
    if last_catchall is None:
        return
    if entries and entries[-1].line != last_catchall.line:
        # There are rules after the last catch-all; do not claim earlier rules never apply.
        return
    for e in entries:
        if e.line >= last_catchall.line:
            continue
        if e.negated:
            continue
        findings.append(
            Finding(
                rule_id="OC200",
                severity="warning",
                message=(
                    f"Rule is shadowed by terminal catch-all {last_catchall.pattern!r} "
                    f"at line {last_catchall.line}; in CODEOWNERS last match wins so this "
                    "rule never takes effect"
                ),
                line=e.line,
                pattern=e.pattern,
                evidence={
                    "shadowed_by_line": last_catchall.line,
                    "shadowed_by": last_catchall.pattern,
                },
            )
        )
