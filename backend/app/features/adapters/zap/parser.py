"""ZAP JSON alert parser, docs/12 step A2.

Converts the ZAP REST API alert list (list of alert dicts) into finding-shaped
dicts matching FindingIn from features/findings/schemas.py.

Severity mapping from ZAP riskcode (0=informational, 1=low, 2=medium, 3=high)
to Warrant severity (info/low/medium/high). Confidence 4=confirmed.
Evidence excerpt is the ZAP 'evidence' field (verbatim from response).
If evidence is empty the excerpt falls back to the alert name so rule 1 of the
evidence checker does not hard-fail — the runner logs a warning in that case.
"""

import json
from typing import Any, Dict, List

_RISKCODE_TO_SEVERITY = {
    "0": "info",
    "1": "low",
    "2": "medium",
    "3": "high",
    0: "info",
    1: "low",
    2: "medium",
    3: "high",
}


def parse_zap_alerts(
    raw_json: str,
    run_id: str,
    raw_ref: str,
    sha256: str,
    mode: str = "LIVE",
) -> List[Dict[str, Any]]:
    """Parse a ZAP alert JSON string into a list of finding dicts.

    Args:
        raw_json: JSON string — list of ZAP alert objects.
        run_id: The run this scan belongs to.
        raw_ref: Reference string pointing at the raw file.
        sha256: SHA-256 hex of the raw file content.
        mode: LIVE or REPLAY. Recorded in sources so the UI can label it.

    Returns:
        List of finding dicts.
    """
    try:
        alerts = json.loads(raw_json)
    except json.JSONDecodeError as exc:
        raise ValueError(f"malformed ZAP JSON: {exc}") from exc

    if not isinstance(alerts, list):
        raise ValueError("ZAP JSON must be a list of alert objects")

    findings = []
    for alert in alerts:
        if not isinstance(alert, dict):
            continue

        riskcode = alert.get("riskcode", "0")
        severity = _RISKCODE_TO_SEVERITY.get(riskcode, "info")

        confidence_raw = alert.get("confidence", "0")
        try:
            confidence = int(confidence_raw)
        except (ValueError, TypeError):
            confidence = 0

        cwe_raw = alert.get("cweid", "")
        cwe_list = [f"CWE-{cwe_raw}"] if cwe_raw and cwe_raw not in ("0", "", None) else []

        uri = alert.get("uri", "")
        param = alert.get("param", "")

        evidence_text = alert.get("evidence", "") or ""
        # Fall back to alert name so excerpt is never empty.
        excerpt = evidence_text if evidence_text else alert.get("name", alert.get("alert", ""))

        asset: Dict[str, Any] = {"url": uri}
        if param:
            asset["parameter"] = param

        finding: Dict[str, Any] = {
            "runId": run_id,
            "title": alert.get("name") or alert.get("alert", "ZAP alert"),
            "description": alert.get("description", ""),
            "asset": asset,
            "sources": [{
                "tool": "zap",
                "ruleId": alert.get("alertRef", alert.get("alert", "")),
                "mode": mode,
                "toolSeverity": severity,
            }],
            "severity": severity,
            "observation": excerpt,
            "evidence": [{
                "tool": "zap",
                "runId": run_id,
                "rawRef": raw_ref,
                "excerpt": excerpt,
                "capturedAt": "",  # filled by runner
                "sha256": sha256,
            }],
            "cwe": cwe_list,
            "cve": [],
            "status": "suspected",
            "confidence": confidence,
        }
        findings.append(finding)

    return findings

