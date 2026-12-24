"""Run testssl.sh against an HTTPS service."""

from typing import Any, Dict

from app.features.adapters.common import run_file_tool
from app.features.adapters.testssl.parser import parse_testssl
from app.features.adapters.testssl.profiles import PROFILES, TIMEOUT_SECONDS


def run_testssl_scan(action: Dict[str, Any]) -> Dict[str, Any]:
    profile = action.get("profile", "")
    if profile not in PROFILES:
        return {"status": "failed", "error": f"unknown profile: {profile}", "findings": []}
    return run_file_tool(
        action, service="testssl", suffix="json", timeout=TIMEOUT_SECONDS,
        command=lambda url, out: PROFILES[profile] + ["--jsonfile", out, url],
        # A protocol row only exists once a handshake happened.
        answered=lambda raw: '"TLS1_2"' in raw or '"TLS1_3"' in raw, check_first=True,
        parse=parse_testssl)
