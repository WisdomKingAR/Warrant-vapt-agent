"""Run WhatWeb. One request per page, aggression level 1."""

from typing import Any, Dict
from urllib.parse import urlsplit, urlunsplit

from app.features.adapters.common import run_file_tool
from app.features.adapters.whatweb.parser import parse_whatweb
from app.features.adapters.whatweb.profiles import PROFILES, TIMEOUT_SECONDS


def _ipv4(url: str) -> str:
    """WhatWeb tries ::1 for localhost and gives up, so name the IPv4 address."""
    parts = urlsplit(url)
    if parts.hostname != "localhost":
        return url
    return urlunsplit(parts._replace(netloc=parts.netloc.replace("localhost", "127.0.0.1")))


def run_whatweb_scan(action: Dict[str, Any]) -> Dict[str, Any]:
    profile = action.get("profile", "")
    if profile not in PROFILES:
        return {"status": "failed", "error": f"unknown profile: {profile}", "findings": []}
    return run_file_tool(
        action, service="whatweb", suffix="json", timeout=TIMEOUT_SECONDS,
        command=lambda url, out: PROFILES[profile] + [f"--log-json={out}", _ipv4(url)],
        answered=lambda raw: '"http_status"' in raw, parse=parse_whatweb)
