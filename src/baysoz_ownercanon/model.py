"""Baysöz Labs (baysozlabs@proton.me) — baysoz-ownercanon."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

SEVERITY_ORDER = {"error": 0, "warning": 1, "note": 2}


@dataclass(frozen=True)
class OwnerEntry:
    raw: str
    line: int
    pattern: str
    owners: tuple[str, ...]
    negated: bool = False


@dataclass(frozen=True)
class Finding:
    rule_id: str
    severity: str
    message: str
    line: int | None = None
    pattern: str | None = None
    evidence: dict[str, Any] = field(default_factory=dict)

    def sort_key(self) -> tuple[int, int, str, str]:
        return (
            SEVERITY_ORDER.get(self.severity, 9),
            self.line or 0,
            self.rule_id,
            self.message,
        )


@dataclass
class AnalysisResult:
    entries: list[OwnerEntry]
    findings: list[Finding]
    stats: dict[str, Any]

    @property
    def ok(self) -> bool:
        return not any(f.severity == "error" for f in self.findings)
