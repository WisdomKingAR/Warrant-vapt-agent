"""Shared helpers for untrusted XML exports."""

import re
from io import StringIO

from defusedxml import ElementTree

_CVE = re.compile(r"CVE-\d{4}-\d{4,}", re.IGNORECASE)


def parse_root(raw: str):
    try:
        return ElementTree.parse(StringIO(raw)).getroot()
    except Exception as exc:
        raise ValueError("invalidFile") from exc


def child_text(node, name: str, default: str = "") -> str:
    for child in node.iter():
        if child.tag.rsplit("}", 1)[-1] == name and child.text:
            return child.text.strip()
    return default


def text_excerpt(raw: str) -> str:
    return raw[:1000]


def severity_from_score(value: str) -> str:
    try:
        score = float(value)
    except (TypeError, ValueError):
        return "info"
    if score >= 9:
        return "critical"
    if score >= 7:
        return "high"
    if score >= 4:
        return "medium"
    if score > 0:
        return "low"
    return "info"


def cves_from(raw: str) -> list[dict]:
    return [{"id": value.upper(), "origin": "rawToolOutput"}
            for value in dict.fromkeys(_CVE.findall(raw))]


def finding(*, raw: str, raw_ref: str, sha256: str, run_id: str, tool: str,
            rule_id: str, title: str, description: str, host: str,
            severity: str, port: int | None = None, url: str | None = None,
            cves: list[dict] | None = None) -> dict:
    excerpt = text_excerpt(raw)
    asset = {"host": host, "port": port, "protocol": "tcp" if port else None}
    if url:
        asset["url"] = url
    return {
        "runId": run_id, "title": title[:200], "description": description[:2000],
        "asset": asset,
        "sources": [{"tool": tool, "ruleId": rule_id or title,
                     "mode": "IMPORT", "toolSeverity": severity}],
        "severity": severity, "observation": title,
        "evidence": [{"tool": tool, "runId": run_id, "rawRef": raw_ref,
                      "excerpt": excerpt, "capturedAt": "", "sha256": sha256}],
        "cwe": [], "cve": cves if cves is not None else cves_from(raw),
        "status": "suspected",
    }
