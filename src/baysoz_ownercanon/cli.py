from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __author__, __email__, __version__
from .parser import read_codeowners
from .render import render_json, render_sarif, render_text
from .rules import analyze_text


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="baysoz-ownercanon",
        description=(
            "Offline CODEOWNERS conformance, coverage, and shadowing oracle with deterministic "
            "SARIF CI gates. Developed by Baysöz Labs (baysozlabs@proton.me)."
        ),
    )
    p.add_argument(
        "--version",
        action="version",
        version=f"baysoz-ownercanon {__version__} — {__author__} <{__email__}>",
    )
    sub = p.add_subparsers(dest="command", required=True)

    scan = sub.add_parser(
        "scan", help="Scan a CODEOWNERS file for conformance and coverage issues"
    )
    scan.add_argument("codeowners", help="Path to CODEOWNERS file")
    scan.add_argument("--root", default=None, help="Repository root to evaluate coverage against")
    scan.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    scan.add_argument("--output", default=None, help="Write report to file instead of stdout")
    scan.add_argument(
        "--no-unowned",
        action="store_true",
        help="Do not emit OC300 for unowned files",
    )
    scan.add_argument(
        "--fail-on",
        choices=["error", "warning", "never"],
        default="error",
        help="Exit non-zero on this severity threshold (default: error)",
    )
    scan.add_argument(
        "--source-name",
        default=None,
        help="Source URI name for SARIF artifact location",
    )

    return p


def _should_fail(result_ok: bool, findings, fail_on: str) -> bool:
    if fail_on == "never":
        return False
    if fail_on == "warning":
        return any(f.severity in ("error", "warning") for f in findings)
    # error
    return any(f.severity == "error" for f in findings)


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command == "scan":
        codeowners_path = Path(args.codeowners)
        if not codeowners_path.exists():
            print(
                f"baysoz-ownercanon: CODEOWNERS file not found: {codeowners_path}",
                file=sys.stderr,
            )
            return 2
        try:
            text = read_codeowners(codeowners_path)
        except OSError as exc:
            print(f"baysoz-ownercanon: cannot read {codeowners_path}: {exc}", file=sys.stderr)
            return 2

        result = analyze_text(
            text,
            repo_root=args.root,
            source=str(codeowners_path),
            include_unowned=not args.no_unowned,
        )

        source_name = args.source_name or str(codeowners_path)
        if args.format == "json":
            out = render_json(result)
        elif args.format == "sarif":
            out = render_sarif(result, source_name=source_name)
        else:
            out = render_text(result)

        if args.output:
            out_path = Path(args.output)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(out, encoding="utf-8")
        else:
            sys.stdout.write(out)

        return 1 if _should_fail(result.ok, result.findings, args.fail_on) else 0

    parser.print_help()
    return 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
