"""Deterministic evidence checker, docs/04 section 3 and docs/12 step 4.2.

All rules are deterministic. No LLM is involved.

1. Excerpt rule: the evidence excerpt must appear verbatim, after whitespace
   normalization, in the stored raw output at the cited rawRef.
2. Integrity rule: the stored raw file's sha256 must match the hash recorded at
   capture, both on the evidence row and on the rawOutputs row when present.
3. CVE rule: a CVE id appears only if it occurs in the raw tool output. One
   that does not is removed and the finding is flagged (docs/04 rule 3), not
   rejected.
4. Asset rule: the finding's host and port must exist in the parsed inventory
   for the run. Inventory is supplied by the caller; when it is not supplied
   the rule is skipped rather than guessed.
5. CWE rule: CWE ids come only from tool output or the analyst, never from a
   model. A CWE that also appears in aiInference is treated as model origin.
6. Severity rule: severity must match a tool severity or come from NVD data.
7. Separation rule: observation and aiInference are stored separately and must
   not be merged.
8. Rejection handling: a rejected finding keeps its reason, stays in the
   database, and is counted in the report limitations.
"""

import json
import os
import re
import sqlite3
from typing import Any, Dict, List, Optional, Tuple

from app.features.findings.api import get_finding, raw_excerpt
from app.features.llm.nvd import lookup_cve
from app.features.evidence.schemas import validate_evidence as schema_validate_evidence
from app.shared.clock import utc_now_string
from app.shared.hashing import sha256_hex

CWE_PATTERN = re.compile(r"^CWE-\d{1,5}$")


def normalize_whitespace(text: str) -> str:
    return " ".join(text.split())


def check_finding(
    conn: sqlite3.Connection,
    finding_id: str,
    inventory: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Check a stored finding against the eight deterministic rules."""
    finding = get_finding(conn, finding_id)
    flags: List[str] = []
    reason: Optional[str] = None
    raw_contents: Dict[str, str] = {}

    if inventory is not None:
        reason = _check_asset(finding, inventory)

    if reason is None:
        for ev in finding.get("evidence", []):
            reason, content = _check_evidence(conn, finding, ev)
            if reason is not None:
                break
            raw_contents[ev["rawRef"].split("#")[0]] = content

    if reason is None:
        reason = _check_cwe(finding)

    if reason is None:
        reason = _check_severity(conn, finding)

    if reason is None:
        reason = _check_separation(finding)

    if reason is not None:
        _mark_rejected(conn, finding_id, reason)
        return {"passed": False, "rejectionReason": reason, "flags": flags}

    _strip_unverified_cves(conn, finding, raw_contents, flags)
    _enrich_verified_cves(conn, finding, raw_contents)
    return {"passed": True, "rejectionReason": None, "flags": flags}


def _check_asset(finding: dict, inventory: List[Dict[str, Any]]) -> Optional[str]:
    """Rule 4. Host and port must exist in the parsed inventory for the run."""
    asset = finding.get("asset", {})
    host = asset.get("host")
    port = asset.get("port")
    for inv in inventory:
        if inv.get("host") != host:
            continue
        inv_port = inv.get("port")
        if port is None or inv_port is None or inv_port == port:
            return None
    return f"asset {host}:{port} not found in inventory"


def _json_string_values(content: str) -> str:
    """All string values of a JSON or JSON lines document, separated by NUL so a
    match cannot span two values. Returns an empty string for other content."""
    try:
        data = json.loads(content)
    except ValueError:
        data = []
        for line in content.splitlines():
            try:
                data.append(json.loads(line))
            except ValueError:
                continue  # a scan stopped at its limit can leave a cut off line
    found: List[str] = []

    def walk(node: Any) -> None:
        if isinstance(node, str):
            found.append(node)
        elif isinstance(node, dict):
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(data)
    return "\x00".join(found)


def _check_evidence(
    conn: sqlite3.Connection, finding: dict, ev: dict
) -> Tuple[Optional[str], str]:
    """Rules 1 and 2. Return (reason or None, file content)."""
    raw_ref = ev.get("rawRef", "")
    file_path = raw_ref.split("#")[0] if "#" in raw_ref else raw_ref

    if not file_path or not os.path.exists(file_path):
        return f"raw file missing: {file_path}", ""

    with open(file_path, "r", encoding="utf-8", errors="replace") as f:
        content = f.read()

    actual_sha = sha256_hex(content)

    expected_sha = ev.get("sha256")
    if expected_sha and actual_sha != expected_sha:
        return f"integrity check failed for {file_path}", content

    recorded = conn.execute(
        "SELECT sha256 FROM rawOutputs WHERE runId = ? AND filePath = ?",
        (finding.get("runId"), file_path),
    ).fetchone()
    if recorded and recorded["sha256"] != actual_sha:
        return f"integrity check failed for {file_path}", content

    excerpt = ev.get("excerpt", "")
    needle = normalize_whitespace(excerpt)
    if needle not in normalize_whitespace(content):
        # A JSON file stores quotes and newlines escaped, so a verbatim HTML snippet
        # such as <script src="main.js"> is not found by a plain text search.
        # Also search the decoded string values of the same raw file.
        decoded = _json_string_values(content)
        if not decoded or needle not in normalize_whitespace(decoded):
            return "evidence excerpt not found in raw output", content

    return None, content


def evidence_problem(conn: sqlite3.Connection, finding: dict) -> Optional[str]:
    """Why this evidence cannot be trusted, or None. For evidence added later."""
    for ev in finding.get("evidence", []):
        reason, _ = _check_evidence(conn, finding, ev)
        if reason is not None:
            return reason
    return None


def _check_cwe(finding: dict) -> Optional[str]:
    """Rule 5. CWE ids must be well formed and must not come from a model."""
    cwes = finding.get("cwe", []) or []
    for value in cwes:
        if not CWE_PATTERN.match(str(value)):
            return f"malformed cwe id: {value}"

    model_text = json.dumps(finding.get("aiInference") or {})
    for value in cwes:
        if value in model_text:
            return f"cwe {value} comes from a model field, not tool output"
    return None


def _check_severity(conn: sqlite3.Connection, finding: dict) -> Optional[str]:
    """Rule 6. Severity must come from the tool or from NVD data."""
    severity = (finding.get("severity") or "").lower()
    tool_severities = {
        (s.get("toolSeverity") or "").lower()
        for s in finding.get("sources", [])
        if s.get("toolSeverity")
    }
    if severity in tool_severities:
        return None

    row = conn.execute(
        "SELECT cvssOrigin FROM findings WHERE findingId = ?",
        (finding.get("findingId"),),
    ).fetchone()
    if row and (row["cvssOrigin"] or "").lower() == "nvd":
        return None

    return "severity has no tool or nvd origin"


def _check_separation(finding: dict) -> Optional[str]:
    """Rule 7. Observation and aiInference stay separate."""
    inference = finding.get("aiInference")
    if inference is None:
        return None
    if not isinstance(inference, dict):
        return "separation rule failed: aiInference must be a separate object"

    observation = finding.get("observation") or ""
    if observation and normalize_whitespace(observation) in normalize_whitespace(
        json.dumps(inference)
    ):
        return "separation rule failed: aiInference repeats the observation"
    return None


def _strip_unverified_cves(
    conn: sqlite3.Connection,
    finding: dict,
    raw_contents: Dict[str, str],
    flags: List[str],
) -> None:
    """Rule 3. Remove rawToolOutput CVEs absent from the raw output and flag."""
    kept = []
    stripped = []
    for item in finding.get("cve", []) or []:
        cve_id = item.get("id") if isinstance(item, dict) else str(item)
        origin = item.get("origin") if isinstance(item, dict) else "rawToolOutput"
        if origin == "rawToolOutput" and cve_id:
            if not any(cve_id in content for content in raw_contents.values()):
                stripped.append(cve_id)
                flags.append(f"cve {cve_id} not present in raw output, removed")
                continue
        kept.append(item)

    if stripped:
        conn.execute(
            "UPDATE findings SET cve = ?, lastSeen = ? WHERE findingId = ?",
            (json.dumps(kept), utc_now_string(), finding.get("findingId")),
        )
        conn.commit()


def _enrich_verified_cves(
    conn: sqlite3.Connection, finding: dict, raw_contents: Dict[str, str]
) -> None:
    for item in finding.get("cve", []) or []:
        cve_id = item.get("id") if isinstance(item, dict) else str(item)
        origin = item.get("origin") if isinstance(item, dict) else "rawToolOutput"
        if origin != "rawToolOutput" or not cve_id:
            continue
        if not any(cve_id in content for content in raw_contents.values()):
            continue
        result = lookup_cve(cve_id, conn=conn)
        if result is None:
            conn.execute(
                "UPDATE findings SET evidenceNotes = ? WHERE findingId = ?",
                ("NVD lookup unavailable, tool severity retained", finding["findingId"]),
            )
        else:
            conn.execute(
                "UPDATE findings SET nvdCvssScore = ?, nvdDescription = ?, evidenceNotes = NULL "
                "WHERE findingId = ?",
                (result.get("cvssScore"), result.get("description"), finding["findingId"]),
            )
        conn.commit()


def _mark_rejected(conn: sqlite3.Connection, finding_id: str, reason: str) -> None:
    conn.execute(
        "UPDATE findings SET status = 'rejected', rejectionReason = ?, lastSeen = ? "
        "WHERE findingId = ?",
        (reason, utc_now_string(), finding_id),
    )
    conn.commit()


def validate_evidence(data: Dict[str, Any]) -> Dict[str, List[str]]:
    return schema_validate_evidence(data)


def get_evidence(conn: sqlite3.Connection, evidence_id: str) -> Dict[str, Any]:
    """One evidence row from the database."""
    return raw_excerpt(conn, evidence_id)


