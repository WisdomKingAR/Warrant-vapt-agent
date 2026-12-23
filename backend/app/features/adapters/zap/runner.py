"""ZAP adapter runner, docs/12 step A2.

REPLAY mode (ZAP_FIXTURE_DIR is set): reads a JSON file from the fixture directory
instead of calling a live ZAP instance. File name: <profile>.json
e.g. zapBaseline.json, zapActive.json. Labelled REPLAY per docs/05 section 1.

LIVE mode: calls ZAP REST API via httpx. Requires ZAP_BASE_URL and ZAP_API_KEY env vars.
If the env vars are absent the runner returns status=failed with an honest error.

The runner never calls live ZAP without explicit configuration. It never invents output.
"""

import json
import os
import time
from pathlib import Path
from typing import Any, Dict

from app.features.adapters.zap.parser import parse_zap_alerts
from app.features.adapters.zap.proof import attach_messages
from app.features.adapters.zap.profiles import (
    PROFILES,
    TIMEOUT_SECONDS,
    POLL_INTERVAL,
    ZAP_API_KEY_ENV,
    ZAP_BASE_URL_ENV,
)
from app.shared.clock import utc_now_string
from app.shared.hashing import sha256_hex
from app.shared.ids import make_id
from app.shared.targets import web_url


def run_zap_scan(action: Dict[str, Any], fixture_dir: str = "") -> Dict[str, Any]:
    """Run a ZAP scan for the given action dict.

    Args:
        action: {actionId, runId, tool, target, profile, parameters}
        fixture_dir: Override path for REPLAY fixtures. Falls back to ZAP_FIXTURE_DIR env var.

    Returns:
        {status, rawFilePath, sha256, findings, error}
    """
    profile = action.get("profile", "zapBaseline")
    target = action.get("target", "")
    run_id = action.get("runId", "")
    action_id = action.get("actionId", make_id("A", 1))

    if profile not in PROFILES:
        return {"status": "failed", "error": f"unknown profile: {profile}",
                "rawFilePath": None, "sha256": None, "findings": []}

    requested_fixtures = fixture_dir or os.environ.get("ZAP_FIXTURE_DIR", "")
    if action.get("mode") == "REPLAY":
        resolved_fixture_dir = requested_fixtures or str(Path(__file__).resolve().parents[5] / "fixtures")
    elif action.get("mode") == "LIVE":
        resolved_fixture_dir = fixture_dir
    else:
        resolved_fixture_dir = requested_fixtures
    if resolved_fixture_dir:
        return _replay_from_fixture(resolved_fixture_dir, profile, run_id, action_id)

    # LIVE mode: require ZAP_BASE_URL and ZAP_API_KEY
    base_url = os.environ.get(ZAP_BASE_URL_ENV, "")
    api_key = os.environ.get(ZAP_API_KEY_ENV, "")
    if not base_url:
        return {"status": "failed",
                "error": "ZAP_BASE_URL not set and ZAP_FIXTURE_DIR not set. Cannot run ZAP.",
                "rawFilePath": None, "sha256": None, "findings": []}

    try:
        scan_url = web_url(target)  # ZAP needs scheme://host:port, never a bare host
    except ValueError as exc:
        return {"status": "failed", "error": f"invalid target: {exc}",
                "rawFilePath": None, "sha256": None, "findings": []}
    return _live_zap(base_url, api_key, profile, scan_url, run_id, action_id)


def _replay_from_fixture(fixture_dir: str, profile: str, run_id: str, action_id: str) -> Dict[str, Any]:
    """REPLAY: read alerts JSON from fixture file. Does not call ZAP."""
    fixture_path = Path(fixture_dir) / f"{profile}.json"
    if not fixture_path.exists():
        # Try the generic fixture names as fallback.
        fallback = Path(fixture_dir) / ("zap_active_alerts.json" if "ctive" in profile else "zap_baseline_alerts.json")
        if fallback.exists():
            fixture_path = fallback
        else:
            return {"status": "failed",
                    "error": f"REPLAY fixture not found: {fixture_path}",
                    "rawFilePath": None, "sha256": None, "findings": []}

    raw_json = fixture_path.read_text(encoding="utf-8")
    file_sha = sha256_hex(raw_json)
    raw_ref = f"{fixture_path}#zap-alerts"
    captured_at = utc_now_string()

    try:
        findings = parse_zap_alerts(raw_json, run_id, raw_ref, file_sha, mode="REPLAY")
    except ValueError as exc:
        return {"status": "failed", "error": str(exc),
                "rawFilePath": str(fixture_path), "sha256": file_sha, "findings": []}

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


def _live_zap(base_url: str, api_key: str, profile: str, target: str,
              run_id: str, action_id: str) -> Dict[str, Any]:
    """LIVE: call ZAP REST API. Requires httpx. Implemented: partial."""
    try:
        import httpx
    except ImportError:
        return {"status": "failed", "error": "httpx not installed",
                "rawFilePath": None, "sha256": None, "findings": []}

    prof = PROFILES[profile]
    headers = {"X-ZAP-API-Key": api_key} if api_key else {}

    try:
        with httpx.Client(base_url=base_url, headers=headers, timeout=TIMEOUT_SECONDS) as client:
            # A clean session, so alerts from earlier scans are not reported again.
            client.get("/JSON/core/action/newSession/",
                       params={"overwrite": "true"}).raise_for_status()

            # An unreachable target must fail, not look like a clean result.
            try:
                client.get("/JSON/core/action/accessUrl/",
                           params={"url": target}).raise_for_status()
            except httpx.HTTPStatusError:
                return {"status": "failed", "error": f"ZAP could not reach {target}",
                        "rawFilePath": None, "sha256": None, "findings": []}

            # Start spider to discover pages.
            resp = client.get("/JSON/spider/action/scan/",
                              params={"url": target, "recurse": "true",
                                      "maxChildren": "10"})
            resp.raise_for_status()
            spider_id = resp.json().get("scan", "0")

            # Wait for spider to finish.
            deadline = time.monotonic() + TIMEOUT_SECONDS
            while time.monotonic() < deadline:
                r = client.get("/JSON/spider/view/status/", params={"scanId": spider_id})
                if int(r.json().get("status", "0")) >= 100:
                    break
                time.sleep(POLL_INTERVAL)

            # Retrieve alerts.
            if prof["type"] == "active":
                scan_resp = client.get("/JSON/ascan/action/scan/",
                                       params={"url": target, "recurse": "true",
                                               "scanPolicyName": prof["policy"]})
                scan_resp.raise_for_status()
                scan_id = scan_resp.json().get("scan", "0")
                while time.monotonic() < deadline:
                    r = client.get("/JSON/ascan/view/status/", params={"scanId": scan_id})
                    if int(r.json().get("status", "0")) >= 100:
                        break
                    time.sleep(POLL_INTERVAL)

            # Passive rules run asynchronously. Wait for the queue to drain so
            # the alert list is complete.
            while time.monotonic() < deadline:
                queue = client.get("/JSON/pscan/view/recordsToScan/")
                if int(queue.json().get("recordsToScan", "0")) == 0:
                    break
                time.sleep(POLL_INTERVAL)

            alerts_resp = client.get("/JSON/alert/view/alerts/",
                                     params={"baseurl": target, "start": "0", "count": "5000"})
            alerts_resp.raise_for_status()
            alerts = alerts_resp.json().get("alerts", [])
            attach_messages(client, alerts)

    except httpx.TimeoutException:
        return {"status": "timedOut", "error": f"ZAP request timed out after {TIMEOUT_SECONDS}s",
                "rawFilePath": None, "sha256": None, "findings": []}
    except httpx.HTTPStatusError as exc:
        return {"status": "failed", "error": f"ZAP HTTP error: {exc}",
                "rawFilePath": None, "sha256": None, "findings": []}
    except Exception as exc:  # noqa: BLE001
        return {"status": "failed", "error": f"ZAP error: {exc}",
                "rawFilePath": None, "sha256": None, "findings": []}

    raw_json = json.dumps(alerts)
    file_sha = sha256_hex(raw_json)
    # The evidence checker reads the raw output from disk, so the alerts must be
    # saved. Without this file every LIVE ZAP finding is rejected as "raw file missing".
    run_dir = Path(os.getenv("RUN_OUTPUT_DIR", "/tmp/warrant_runs")) / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    raw_file = run_dir / f"{action_id}_zap.json"
    raw_file.write_text(raw_json, encoding="utf-8")
    raw_ref = f"{raw_file}#zap-alerts"
    captured_at = utc_now_string()

    try:
        findings = parse_zap_alerts(raw_json, run_id, raw_ref, file_sha, mode="LIVE")
    except ValueError as exc:
        return {"status": "failed", "error": str(exc),
                "rawFilePath": str(raw_file), "sha256": file_sha, "findings": []}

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


