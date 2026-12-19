"""Baysöz Labs (baysozlabs@proton.me) — baysoz-ownercanon."""

from __future__ import annotations

from pathlib import Path

from .model import OwnerEntry


def parse_codeowners(text: str) -> tuple[list[OwnerEntry], list[dict[str, object]]]:
    """Parse CODEOWNERS text.

    Returns (entries, parse_errors). parse_errors are dicts with line/message/raw.
    """
    entries: list[OwnerEntry] = []
    errors: list[dict[str, object]] = []
    for idx, raw_line in enumerate(text.splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        # Inline comments are not officially supported in CODEOWNERS.
        # Conservative behavior: ignore tokens after a standalone '#'.
        parts = stripped.split()
        if "#" in parts:
            hash_at = parts.index("#")
            parts = parts[:hash_at]
        if not parts:
            continue
        pattern = parts[0]
        owners = tuple(parts[1:])
        negated = pattern.startswith("!")
        # GitHub treats '!' as negation (no owners) in CODEOWNERS-like semantics; we record it.
        entries.append(
            OwnerEntry(
                raw=raw_line.rstrip("\n"),
                line=idx,
                pattern=pattern,
                owners=owners,
                negated=negated,
            )
        )
    return entries, errors


def read_codeowners(path: str | Path) -> str:
    p = Path(path)
    return p.read_text(encoding="utf-8")
