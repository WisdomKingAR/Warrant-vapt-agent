"""Nikto subprocess runner, docs/12 step A3.

REPLAY mode (NIKTO_FIXTURE_DIR env var set): reads JSON or text from fixture directory.
LIVE mode: runs nikto binary. Requires the binary in PATH.

Nikto is classified passive per docs/05 section 2.
Raw output is saved to run output dir. Binary output path comes from profiles.py.
"""

import json
import os
import subprocess
import shutil
from pathlib import Path
from typing import Any, Dict

from app.features.adapters.nikto.parser import parse_nikto_output
from app.features.adapters.nikto.profiles import PROFILES, TIMEOUT_SECONDS
from app.shared.clock import utc_now_string
from app.shared.hashing import sha256_hex
from app.shared.ids import make_id
from app.shared.targets import has_service_part, parse_target, web_url


def run_nikto_scan(action: Dict[str, Any], fixture_dir: str = "") -> Dict[str, Any]:
    """Run a Nikto scan for the given action dict.

    Args:
        action: {actionId, runId, tool, target, profile, parameters}
        fixture_dir: Override path for REPLAY fixtures.

    Returns:
        {status, rawFilePath, sha256, findings, error, mode}
    """
    profile = action.get("profile", "niktoDefault")
    target = action.get("target", "")
    run_id = action.get("runId", "")
    action_id = action.get("actionId", make_id("A", 1))

    if profile not in PROFILES:
        return {"status": "failed", "error": f"unknown profile: {profile}",
                "rawFilePath": None, "sha256": None, "findings": []}

    requested_fixtures = fixture_dir or os.environ.get("NIKTO_FIXTURE_DIR", "")
    if action.get("mode") == "REPLAY":
        resolved_fixture_dir = requested_fixtures or str(Path(__file__).resolve().parents[5] / "fixtures")
    elif action.get("mode") == "LIVE":
        resolved_fixture_dir = fixture_dir
    else:
        resolved_fixture_dir = requested_fixtures
    if resolved_fixture_dir:
        return _replay_from_fixture(resolved_fixture_dir, run_id, action_id, target)

    # LIVE mode.
    if not shutil.which("nikto") and not shutil.which("perl"):
        return {"status": "failed",
                "error": "nikto binary not available in this environment",
                "rawFilePath": None, "sha256": None, "findings": []}

    run_dir = Path(os.getenv("RUN_OUTPUT_DIR", "/tmp/warrant_runs")) / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    raw_file = run_dir / f"{action_id}_nikto.json"

    try:
        host_arg = web_url(target) if has_service_part(target) else parse_target(target).host
    except ValueError as exc:
        return {"status": "failed", "error": f"invalid target: {exc}",
                "rawFilePath": None, "sha256": None, "findings": []}
    args = ["nikto"] + PROFILES[profile] + [str(raw_file), "-h", host_arg]

    try:
        proc = subprocess.run(args, capture_output=True, timeout=TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        return {"status": "timedOut", "error": f"nikto timed out after {TIMEOUT_SECONDS}s",
                "rawFilePath": str(raw_file) if raw_file.exists() else None,
                "sha256": None, "findings": []}
    except FileNotFoundError:
        return {"status": "failed", "error": "nikto binary not found",
                "rawFilePath": None, "sha256": None, "findings": []}

    output_source = raw_file if raw_file.exists() else None
    if output_source is None:
        return {"status": "failed", "error": "nikto ran but produced no output file",
                "rawFilePath": None, "sha256": None, "findings": []}

    raw_content = output_source.read_text(encoding="utf-8", errors="replace")
    file_sha = sha256_hex(raw_content)
    raw_ref = f"{output_source}#nikto-json"
    captured_at = utc_now_string()

    findings = parse_nikto_output(raw_content, run_id, raw_ref, file_sha,
                                  target_host=target, mode="LIVE")
    for f in findings:
        for ev in f.get("evidence", []):
            ev["capturedAt"] = captured_at

    return {
        "status": "done",
        "rawFilePath": str(output_source),
        "sha256": file_sha,
        "findings": findings,
        "error": None,
        "mode": "LIVE",
    }


def _replay_from_fixture(fixture_dir: str, run_id: str, action_id: str, target: str) -> Dict[str, Any]:
    """REPLAY: read nikto output from fixture file."""
    base = Path(fixture_dir)
    json_file = base / "nikto_output.json"
    if not json_file.exists():
        return {"status": "failed",
                "error": f"REPLAY fixture not found: {json_file}",
                "rawFilePath": None, "sha256": None, "findings": []}

    raw_content = json_file.read_text(encoding="utf-8")
    file_sha = sha256_hex(raw_content)
    raw_ref = f"{json_file}#nikto-json"
    captured_at = utc_now_string()

    findings = parse_nikto_output(raw_content, run_id, raw_ref, file_sha,
                                  target_host=target, mode="REPLAY")
    for f in findings:
        for ev in f.get("evidence", []):
            ev["capturedAt"] = captured_at

    return {
        "status": "done",
        "rawFilePath": str(json_file),
        "sha256": file_sha,
        "findings": findings,
        "error": None,
        "mode": "REPLAY",
    }



