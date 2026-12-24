"""ZAP JSON alert parser, docs/12 step A2.

Converts the ZAP REST API alert list (list of alert dicts) into finding-shaped
dicts matching FindingIn from features/findings/schemas.py.

Severity mapping from ZAP riskcode (0=informational, 1=low, 2=medium, 3=high)
to Warrant severity (info/low/medium/high). Confidence 4=confirmed.
Evidence is the request line, the response headers and the matched text (see
proof.py). A recording without them quotes the match, else the alert name.
"""

import json
from typing import Any, Dict, List
from urllib.parse import urlsplit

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


_RISK_TEXT = {"informational": "0", "info": "0", "low": "1", "medium": "2", "high": "3"}
_CONFIDENCE_TEXT = {"false positive": "0", "low": "1", "medium": "2", "high": "3", "confirmed": "4"}


def _normalize_api_alert(alert: Dict[str, Any]) -> Dict[str, Any]:
    """Accept the shape ZAP's live API returns as well as the recorded fixtures.

    The live API gives risk as text ("Medium"), confidence as text ("High"),
    the address as url and the rule as pluginId. The fixtures use riskcode,
    numeric confidence, uri and alertRef. Without this every live alert came out
    with an empty asset and severity info, and then failed to store.
    """
    a = dict(alert)
    if "riskcode" not in a and a.get("risk"):
        first_word = str(a["risk"]).strip().lower().split(" ")[0]
        a["riskcode"] = _RISK_TEXT.get(first_word, "0")
    if not a.get("uri") and a.get("url"):
        a["uri"] = a["url"]
    confidence = str(a.get("confidence", "")).strip().lower()
    if confidence in _CONFIDENCE_TEXT:
        a["confidence"] = _CONFIDENCE_TEXT[confidence]
    if "alertRef" not in a and a.get("pluginId"):
        a["alertRef"] = str(a["pluginId"])
    return a


def _quotes(alert: Dict[str, Any], matched: str, fallback: str) -> List[str]:
    """What to quote: the request, the response head, and the matched text.

    A missing header has no matched text, so the response itself is the proof.
    Older recordings have neither, and quote the match or the alert name.
    """
    request = str(alert.get("requestLine") or "")[:1000]
    response = str(alert.get("responseHeader") or "")[:1000]
    quotes = [text for text in (request, response) if text]
    if matched and matched[:1000] not in response:
        quotes.append(matched[:1000])
    return quotes or [fallback[:1000]]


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
    pages: Dict[tuple, list] = {}  # one finding per rule, ZAP lists it per page
    for alert in alerts:
        if not isinstance(alert, dict):
            continue
        alert = _normalize_api_alert(alert)

        riskcode = alert.get("riskcode", "0")
        severity = _RISKCODE_TO_SEVERITY.get(riskcode, "info")

        confidence_raw = alert.get("confidence", "0")
        try:
            confidence = int(confidence_raw)
        except (ValueError, TypeError):
            confidence = 0

        cwe_raw = alert.get("cweid", "")
        # ZAP writes -1 or 0 when a rule has no CWE.
        cwe_list = [f"CWE-{cwe_raw}"] if str(cwe_raw).isdigit() and int(cwe_raw) > 0 else []

        uri = alert.get("uri", "")
        param = alert.get("param", "")

        evidence_text = alert.get("evidence", "") or ""
        # Fall back to alert name so excerpt is never empty.
        excerpt = evidence_text if evidence_text else alert.get("name", alert.get("alert", ""))

        # The finding schema requires asset.host and rejects unknown keys. Without a
        # host no ZAP finding could be stored, in REPLAY or LIVE.
        host, port = "", None
        try:
            parts = urlsplit(uri)
            host = parts.hostname or ""
            port = parts.port or {"http": 80, "https": 443}.get(parts.scheme)
        except ValueError:
            pass
        asset: Dict[str, Any] = {"host": host or "unknown", "port": port,
                                 "protocol": "tcp", "url": uri}
        if param:
            asset["parameter"] = param
        excerpt = excerpt[:1000]  # schema cap. A prefix is still verbatim raw output.

        key = (alert.get("alertRef"), alert.get("name") or alert.get("alert"), host, port)
        if key in pages:
            pages[key].append(uri)
            continue
        pages[key] = [uri]

        finding: Dict[str, Any] = {
            "runId": run_id,
            "title": (alert.get("name") or alert.get("alert", "ZAP alert"))[:200],
            "description": (alert.get("description", "") or "")[:2000],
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
                "excerpt": quote,
                "capturedAt": "",  # filled by runner
                "sha256": sha256,
            } for quote in _quotes(alert, evidence_text, excerpt)],
            "cwe": cwe_list,
            "cve": [],
            "status": "suspected",
        }
        findings.append(finding)

    for finding, uris in zip(findings, pages.values()):
        uris = list(dict.fromkeys(uris))
        if len(uris) > 1:
            finding["title"] = f"{finding['title'][:170]} ({len(uris)} pages)"
            listed = ", ".join(uris[:10])[:700]
            finding["description"] = f"{finding['description'][:1200]} Pages: {listed}"

    return findings



