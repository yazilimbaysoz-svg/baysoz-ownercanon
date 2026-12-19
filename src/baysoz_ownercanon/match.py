"""Baysöz Labs (baysozlabs@proton.me) — baysoz-ownercanon."""

from __future__ import annotations

import fnmatch
from pathlib import PurePosixPath


def normalize_path(path: str) -> str:
    p = path.replace("\\", "/").strip()
    while p.startswith("./"):
        p = p[2:]
    if p.startswith("/"):
        p = p[1:]
    if p.endswith("/") and p != "":
        p = p[:-1]
    return p


def _pattern_is_anchored(pattern: str) -> bool:
    # In CODEOWNERS/gitignore semantics: contains a slash (other than trailing) => anchored to root.
    p = pattern[:-1] if pattern.endswith("/") else pattern
    return "/" in p


def _split_pattern(pattern: str) -> tuple[str, bool, bool]:
    neg = pattern.startswith("!")
    p = pattern[1:] if neg else pattern
    anchored = p.startswith("/")
    if anchored:
        p = p[1:]
    dir_only = p.endswith("/")
    if dir_only:
        p = p[:-1]
    return p, anchored or _pattern_is_anchored(pattern), dir_only


def matches(pattern: str, path: str) -> bool:
    """Return True if CODEOWNERS pattern matches path.

    Implements a conservative subset of gitignore/CODEOWNERS semantics:
    - last segment wildcards via fnmatch
    - '**' supported
    - leading '/' or internal '/' anchors to repository root
    - trailing '/' means directory (matches path itself or any descendant)
    - unanchored patterns may match at any level
    """
    raw = pattern.strip()
    if not raw or raw == "!":
        return False
    p, anchored, dir_only = _split_pattern(raw)
    if not p:
        return False
    path_n = normalize_path(path)
    if not path_n:
        return False

    # Directory patterns match the directory itself and anything below.

    if "**" in p:
        return _match_glob(p, path_n, anchored=anchored, dir_only=dir_only)

    if anchored:
        return _match_anchored(p, path_n, dir_only=dir_only)

    # Unanchored: may match basename or any suffix path.
    if "/" in p:
        # contains slash but wasn't anchored only by leading slash; treat as anchored per gitignore.
        return _match_anchored(p, path_n, dir_only=dir_only)
    # No slash: match against basename or any path component/filename.
    name = PurePosixPath(path_n).name
    if fnmatch.fnmatchcase(name, p):
        return True
    # Also match directory name segments for dir_only patterns like "build/"
    if dir_only:
        parts = path_n.split("/")
        return any(fnmatch.fnmatchcase(part, p) for part in parts[:-1]) or fnmatch.fnmatchcase(
            parts[-1], p
        )
    # For file patterns, also allow matching when the path is exactly that name in root
    return fnmatch.fnmatchcase(path_n, p)


def _match_anchored(pattern: str, path: str, *, dir_only: bool) -> bool:
    if dir_only:
        # pattern is a dir prefix
        if path == pattern or path.startswith(pattern + "/"):
            return True
        # also allow glob in dir name
        if fnmatch.fnmatchcase(path, pattern) or fnmatch.fnmatchcase(path, pattern + "/*"):
            # conservative
            pass
        # segment-wise match for globs
        return _match_glob(pattern, path, anchored=True, dir_only=True)
    return _match_glob(pattern, path, anchored=True, dir_only=False)


def _match_glob(pattern: str, path: str, *, anchored: bool, dir_only: bool) -> bool:
    # Convert a limited glob to regex-like matching by segment.
    pat_parts = pattern.split("/")
    path_parts = path.split("/")

    if dir_only:
        # dir_only: pattern must match a prefix of path (as directory)
        if anchored:
            return _match_parts(pat_parts, path_parts, prefix=True)
        # unanchored dir pattern with slashes treated anchored; no-slash handled elsewhere
        # try at every starting position
        for i in range(len(path_parts)):
            if _match_parts(pat_parts, path_parts[i:], prefix=True):
                return True
        return False

    if anchored:
        return _match_parts(pat_parts, path_parts, prefix=False)

    # unanchored with slashes: try suffix alignment
    for i in range(len(path_parts)):
        if _match_parts(pat_parts, path_parts[i:], prefix=False):
            return True
    return False


def _match_parts(pat: list[str], path: list[str], *, prefix: bool) -> bool:
    # Recursive-ish with memo-friendly small inputs; use iterative with backtracking limited.
    # Paths in CI are small; this is safe.
    return _match_parts_bt(tuple(pat), tuple(path), 0, 0, prefix)


def _match_parts_bt(
    pat: tuple[str, ...],
    path: tuple[str, ...],
    pi: int,
    pj: int,
    prefix: bool,
) -> bool:
    while pi < len(pat):
        part = pat[pi]
        if part == "**":
            # ** can match zero or more segments
            if pi == len(pat) - 1:
                return True  # matches rest
            # try consuming zero..remaining path segments
            for skip in range(pj, len(path) + 1):
                if _match_parts_bt(pat, path, pi + 1, skip, prefix):
                    return True
            return False
        if pj >= len(path):
            # allow trailing /** match? no, handled above
            return False
        if not fnmatch.fnmatchcase(path[pj], part):
            return False
        pi += 1
        pj += 1
    if prefix:
        # pattern consumed: matches if it consumed at least one path segment and
        # either exact or path has more segments (i.e. is inside dir)
        return pj <= len(path) and pj >= 1 and (pj == len(path) or pj < len(path))
    return pj == len(path)
