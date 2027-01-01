from dataclasses import asdict
import json

from .checks import AuditReport


def format_json(report: AuditReport) -> str:
    return json.dumps(asdict(report), indent=2, ensure_ascii=False)


def format_markdown(report: AuditReport) -> str:
    badge = {"PASS": "✅", "WARN": "⚠️", "FAIL": "❌"}
    lines = [
        f"# SEO & Infrastructure Audit: `{report.final_url}`",
        "",
        f"**Overall Score:** `{report.score}/100` | **HTTP:** `{report.status_code}` | **TTFB:** `{report.ttfb_ms:.0f} ms`",
        f"**Platform:** `{'WordPress' if report.signals.is_wordpress else 'Custom / Other'}`",
        "",
        "| Check | Status | Details |",
        "| --- | --- | --- |",
    ]
    for f in report.findings:
        icon = badge.get(f.status, "•")
        lines.append(f"| {f.name} | {icon} {f.status} | {f.detail} |")
    return "\n".join(lines)


def format_text(report: AuditReport) -> str:
    lines = [
        f"=== SEO & Infra Audit: {report.final_url} ===",
        f"Score: {report.score}/100 | HTTP: {report.status_code} | TTFB: {report.ttfb_ms:.0f} ms",
        f"WordPress detected: {'Yes' if report.signals.is_wordpress else 'No'}",
        "-" * 60,
    ]
    for f in report.findings:
        lines.append(f"[{f.status:4}] {f.name:<22} -> {f.detail}")
    return "\n".join(lines)
