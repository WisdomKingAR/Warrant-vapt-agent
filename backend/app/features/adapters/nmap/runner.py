"""Nmap subprocess runner, docs/05 section 3.

Runs nmap with a fixed argument list from profiles.py, saves the raw XML output
to a run directory, computes sha256, and hands the raw file to the parser.

If the nmap binary is not found or Docker is not available, the runner returns
a failed status with an honest error message. It never invents output.

Timeout: TIMEOUT_SECONDS from profiles.py. Kill process on timeout, mark timedOut.
Raw file is kept even on failure so the caller can inspect it.
"""

import os
import re
import subprocess
import shutil
from pathlib import Path
from typing import Any, Dict, Optional

from app.features.adapters.nmap.parser import parse_nmap_xml
from app.features.adapters.nmap.profiles import PROFILES, TIMEOUT_SECONDS, build_args
from app.shared.clock import utc_now_string
from app.shared.hashing import sha256_hex
from app.shared.ids import make_id
from app.shared.targets import parse_target


def _nmap_available() -> bool:
    return shutil.which("nmap") is not None


_PORT_LIST = re.compile(r"^\d{1,5}(?:-\d{1,5})?(?:,\d{1,5}(?:-\d{1,5})?)*$")


def _ports_argument(parameters: Dict[str, Any], url_port) -> Optional[str]:
    """A validated port list from parameters, else the port written in the target."""
    wanted = str(parameters.get("ports", "")).strip().replace(" ", "")
    if wanted and len(wanted) <= 64 and _PORT_LIST.match(wanted):
        return wanted
    return str(url_port) if url_port else None


def run_nmap_subprocess(
    action: Dict[str, Any],
    output_dir: Path,
    fixture_dir: str = "",
) -> Dict[str, Any]:
    """Run nmap and return the adapter contract dict.

    Args:
        action: {actionId, runId, tool, target, profile, parameters}
        output_dir: Directory to write the raw XML output file.

    Returns:
        {status, rawFilePath, sha256, findings, error}
    """
    profile = action.get("profile", "nmapDiscovery")
    target = action.get("target", "")
    run_id = action.get("runId", "")
    action_id = action.get("actionId", make_id("A", 1))

    if profile not in PROFILES:
        return {"status": "failed", "error": f"unknown profile: {profile}",
                "rawFilePath": None, "sha256": None, "findings": []}

    requested_fixtures = fixture_dir or os.environ.get("NMAP_FIXTURE_DIR", "")
    if action.get("mode") == "REPLAY":
        resolved_fixture_dir = requested_fixtures or str(Path(__file__).resolve().parents[5] / "fixtures")
    elif action.get("mode") == "LIVE":
        resolved_fixture_dir = fixture_dir
    else:
        resolved_fixture_dir = requested_fixtures
    if resolved_fixture_dir:
        return _replay_from_fixture(resolved_fixture_dir, profile, run_id)

    if not _nmap_available():
        return {"status": "failed", "error": "nmap binary not available in this environment",
                "rawFilePath": None, "sha256": None, "findings": []}

    try:
        parsed_target = parse_target(target)
    except ValueError as exc:
        return {"status": "failed", "error": f"invalid target: {exc}",
                "rawFilePath": None, "sha256": None, "findings": []}
    ports = _ports_argument(action.get("parameters") or {}, parsed_target.port)

    output_dir.mkdir(parents=True, exist_ok=True)
    raw_file = output_dir / f"{action_id}_nmap.xml"
    # nmap wants a bare host. The URL and port were reduced above.
    args = ["nmap"] + build_args(profile, ports) + [str(raw_file), parsed_target.host]

    try:
        proc = subprocess.run(
            args,
            capture_output=True,
            timeout=TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        return {"status": "timedOut", "error": f"nmap timed out after {TIMEOUT_SECONDS}s",
                "rawFilePath": str(raw_file) if raw_file.exists() else None,
                "sha256": None, "findings": []}
    except FileNotFoundError:
        return {"status": "failed", "error": "nmap binary not found",
                "rawFilePath": None, "sha256": None, "findings": []}

    if proc.returncode != 0:
        stderr = proc.stderr.decode("utf-8", errors="replace")[:500]
        return {"status": "failed", "error": f"nmap exit {proc.returncode}: {stderr}",
                "rawFilePath": str(raw_file) if raw_file.exists() else None,
                "sha256": None, "findings": []}

    if not raw_file.exists():
        return {"status": "failed", "error": "nmap ran but produced no output file",
                "rawFilePath": None, "sha256": None, "findings": []}

    xml_content = raw_file.read_text(encoding="utf-8", errors="replace")
    file_sha = sha256_hex(xml_content)
    captured_at = utc_now_string()
    raw_ref = f"{raw_file}#nmap-xml"

    try:
        findings = parse_nmap_xml(xml_content, run_id, raw_ref, file_sha)
    except ValueError as exc:
        return {"status": "failed", "error": str(exc),
                "rawFilePath": str(raw_file), "sha256": file_sha, "findings": []}

    # Stamp evidence capturedAt now that we have the real time.
    for f in findings:
        for ev in f.get("evidence", []):
            ev["capturedAt"] = captured_at

    return {
        "status": "done",
        "rawFilePath": str(raw_file),
        "sha256": file_sha,
        "findings": findings,
        "error": None,
        "mode": "LIVE",
    }


def _replay_from_fixture(
    fixture_dir: str, profile: str, run_id: str
) -> Dict[str, Any]:
    """REPLAY: parse a recorded Nmap XML fixture. Never invents output."""
    base = Path(fixture_dir)
    name = "nmap_discovery.xml" if "iscovery" in profile else "nmap_service.xml"
    fixture_path = base / name
    if not fixture_path.exists():
        return {"status": "failed",
                "error": f"REPLAY fixture not found: {fixture_path}",
                "rawFilePath": None, "sha256": None, "findings": []}

    xml_content = fixture_path.read_text(encoding="utf-8", errors="replace")
    file_sha = sha256_hex(xml_content)
    raw_ref = f"{fixture_path}#nmap-xml"
    captured_at = utc_now_string()

    try:
        findings = parse_nmap_xml(xml_content, run_id, raw_ref, file_sha, mode="REPLAY")
    except ValueError as exc:
        return {"status": "failed", "error": str(exc), "rawFilePath": str(fixture_path),
                "sha256": file_sha, "findings": []}

    for f in findings:
        for ev in f.get("evidence", []):
            ev["capturedAt"] = captured_at

    return {
        "status": "done",
        "rawFilePath": str(fixture_path),
        "sha256": file_sha,
        "findings": findings,
        "error": None,
        "mode": "REPLAY",
    }



