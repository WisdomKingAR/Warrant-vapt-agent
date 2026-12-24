"""Run Nuclei. Active, so the gate holds it for the analyst before this is called."""

import json
from typing import Any, Dict

from app.features.adapters.common import run_file_tool
from app.features.adapters.nuclei.parser import parse_nuclei
from app.features.adapters.nuclei.profiles import PROFILES, TIMEOUT_SECONDS
from app.shared.redact_headers import redact_headers


def _clean(raw: str) -> str:
    """Remove credentials from every captured request and response before saving."""
    lines = []
    for line in raw.splitlines():
        try:
            match = json.loads(line)
        except ValueError:
            continue
        for key in ("request", "response", "curl-command"):
            if isinstance(match.get(key), str):
                match[key] = redact_headers(match[key])
        match.pop("curl-command", None)
        lines.append(json.dumps(match))
    return "".join(f"{line}\n" for line in lines)


def run_nuclei_scan(action: Dict[str, Any]) -> Dict[str, Any]:
    profile = action.get("profile", "")
    if profile not in PROFILES:
        return {"status": "failed", "error": f"unknown profile: {profile}", "findings": []}
    return run_file_tool(
        action, service="nuclei", suffix="jsonl", timeout=TIMEOUT_SECONDS,
        command=lambda url, out: PROFILES[profile] + ["-output", out, "-u", url],
        clean=_clean, check_first=True, empty_ok=True, parse=parse_nuclei)
