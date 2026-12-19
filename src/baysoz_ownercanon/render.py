from __future__ import annotations

import json
from typing import Any

from . import __version__
from .model import AnalysisResult

RULE_DESCRIPTIONS: dict[str, str] = {
    "OC001": "CODEOWNERS parse error.",
    "OC100": "Invalid owner token.",
    "OC110": "Rule declares no owners.",
    "OC120": "Negated pattern declares owners.",
    "OC130": "Duplicate CODEOWNERS pattern.",
    "OC140": "Catch-all ownership rule.",
    "OC200": "Rule shadowed by later catch-all (dead rule).",
    "OC300": "Repository file has no CODEOWNERS match.",
    "OC310": "CODEOWNERS pattern matches no files.",
    "OC900": "Repository root not found.",
}

SEVERITY_TO_SARIF = {"error": "error", "warning": "warning", "note": "note"}


def render_text(result: AnalysisResult) -> str:
    lines: list[str] = []
    lines.append("baysoz-ownercanon report")
    lines.append(f"source: {result.stats.get('source', 'CODEOWNERS')}")
    lines.append(
        "entries={entry_count} owner_rules={owner_rule_count} negations={negation_count} "
        "files={file_count} covered={covered_count} unowned={unowned_count}".format(**result.stats)
    )
    lines.append(
        "findings={total} errors={error_count} warnings={warning_count} notes={note_count}".format(
            total=len(result.findings),
            **result.stats,
        )
    )
    has_errors = result.stats.get("error_count", 0) > 0
    has_warnings = result.stats.get("warning_count", 0) > 0
    if not result.findings:
        lines.append("status: PASS")
        return "\n".join(lines) + "\n"
    if has_errors:
        lines.append("status: FAIL")
    elif has_warnings:
        lines.append("status: WARN")
    else:
        lines.append("status: PASS_WITH_NOTES")
    for f in result.findings:
        loc = f"line {f.line}" if f.line else "-"
        pat = f.pattern if f.pattern else "-"
        lines.append(f"- [{f.severity.upper()}] {f.rule_id} {loc} pattern={pat} :: {f.message}")
    return "\n".join(lines) + "\n"


def render_json(result: AnalysisResult) -> str:
    payload: dict[str, Any] = {
        "tool": {
            "name": "baysoz-ownercanon",
            "version": __version__,
            "vendor": "Baysöz Labs",
            "contact": "baysozlabs@proton.me",
        },
        "stats": result.stats,
        "ok": result.ok,
        "findings": [
            {
                "rule_id": f.rule_id,
                "severity": f.severity,
                "message": f.message,
                "line": f.line,
                "pattern": f.pattern,
                "evidence": f.evidence,
            }
            for f in result.findings
        ],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=False) + "\n"


def render_sarif(result: AnalysisResult, *, source_name: str = "CODEOWNERS") -> str:
    rules = []
    seen: set[str] = set()
    for f in result.findings:
        if f.rule_id in seen:
            continue
        seen.add(f.rule_id)
        rules.append(
            {
                "id": f.rule_id,
                "name": f.rule_id,
                "shortDescription": {"text": RULE_DESCRIPTIONS.get(f.rule_id, f.rule_id)},
                "defaultConfiguration": {"level": SEVERITY_TO_SARIF.get(f.severity, "warning")},
                "properties": {"precision": "very-high"},
            }
        )
    # Ensure stable rule ordering
    rules.sort(key=lambda r: r["id"])

    results = []
    for f in result.findings:
        region: dict[str, Any] = {}
        if f.line is not None:
            region["startLine"] = f.line
        physical = {
            "artifactLocation": {"uri": source_name},
        }
        if region:
            physical["region"] = region
        results.append(
            {
                "ruleId": f.rule_id,
                "level": SEVERITY_TO_SARIF.get(f.severity, "warning"),
                "message": {"text": f.message},
                "locations": [{"physicalLocation": physical}],
                "properties": {
                    "pattern": f.pattern,
                    **{k: v for k, v in f.evidence.items() if isinstance(k, str)},
                },
            }
        )

    sarif = {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "baysoz-ownercanon",
                        "version": __version__,
                        "informationUri": "https://github.com/yazilimbaysoz-svg/baysoz-ownercanon",
                        "organization": "Baysöz Labs",
                        "contact": {"email": "baysozlabs@proton.me"},
                        "rules": rules,
                    }
                },
                "results": results,
                "invocations": [
                    {
                        "executionSuccessful": True,
                        "properties": {"vendor": "Baysöz Labs", "contact": "baysozlabs@proton.me"},
                    }
                ],
            }
        ],
    }
    return json.dumps(sarif, indent=2, ensure_ascii=False) + "\n"
