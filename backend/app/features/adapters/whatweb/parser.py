"""WhatWeb --log-json output: one entry per page it fetched."""

import json
from typing import Any, Dict, List

from app.features.adapters.common import web_finding

_NOISE = {"Country", "IP"}


def _seen(plugins: Dict[str, Any]) -> str:
    parts = []
    for name, detail in sorted(plugins.items()):
        if name in _NOISE:
            continue
        values = (detail.get("version") or detail.get("string") or []) if isinstance(detail, dict) else []
        parts.append(f"{name} [{', '.join(str(v) for v in values)}]" if values else name)
    return ", ".join(parts)


def parse_whatweb(raw: str, run_id: str, raw_ref: str, sha256: str, url: str) -> List[Dict[str, Any]]:
    findings = []
    # One entry per line, so each excerpt is exactly what WhatWeb wrote.
    for line in raw.splitlines():
        line = line.strip().strip(",")
        if not line.startswith("{"):
            continue
        entry = json.loads(line)
        seen = _seen(entry.get("plugins") or {})
        if not seen:
            continue
        page = str(entry.get("target") or url)
        findings.append(web_finding(
            tool="whatweb", rule_id="technologies", title="Technologies identified on the web service",
            severity="info", observation=f"{page} answered {entry.get('http_status')}: {seen}",
            description=f"Seen on {page}: {seen}", quotes=[line], run_id=run_id,
            raw_ref=raw_ref, sha256=sha256, url=url))
        break  # redirects repeat the same technologies
    return findings
