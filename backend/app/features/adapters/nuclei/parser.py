"""Nuclei JSONL output: one match per line, with its request and response."""

import json
import re
from typing import Any, Dict, List

from app.features.adapters.common import web_finding

_SEVERITY = {"low": "low", "medium": "medium", "high": "high", "critical": "critical"}


def _ids(values: Any, kind: str) -> List[str]:
    listed = values if isinstance(values, list) else [values]
    return [str(v).upper() for v in listed if v and re.fullmatch(rf"{kind}-\d[\d-]*", str(v), re.I)]


def parse_nuclei(raw: str, run_id: str, raw_ref: str, sha256: str, url: str) -> List[Dict[str, Any]]:
    findings, seen = [], set()
    for line in raw.splitlines():
        if not line.startswith("{"):
            continue
        try:
            match = json.loads(line)
        except ValueError:
            continue  # the last line of a scan stopped at its limit
        rule, matcher = str(match.get("template-id", "")), str(match.get("matcher-name") or "")
        if (rule, matcher) in seen:
            continue
        seen.add((rule, matcher))
        info = match.get("info") or {}
        classes = info.get("classification") or {}
        response = str(match.get("response") or "")
        quotes = [str(match.get("request") or "").split("\r\n", 1)[0],
                  response.split("\r\n\r\n", 1)[0]]
        quotes += [str(v) for v in (match.get("extracted-results") or [])[:2]]
        where = str(match.get("matched-at") or url)
        name = str(info.get("name") or rule)
        title = f"{name}: {matcher}" if matcher else name
        findings.append(web_finding(
            tool="nuclei", rule_id=f"{rule}:{matcher}" if matcher else rule, title=title,
            severity=_SEVERITY.get(str(info.get("severity", "")).lower(), "info"),
            observation=f"Template {rule} matched at {where}",
            description=str(info.get("description") or ""),
            quotes=[q for q in quotes if q.strip()] or [line], run_id=run_id, raw_ref=raw_ref,
            sha256=sha256, url=url, cwe=_ids(classes.get("cwe-id"), "CWE"),
            cve=_ids(classes.get("cve-id"), "CVE")))
    return findings
