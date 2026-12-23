"""Finding storage and docs/06 validation rules, docs/12 step 4.1.

The adapter layer hands parsed findings here. The evidence checker (next
step) flips rejected findings, so a rejected finding stored with reason is
intentionally accepted on input, rule 9 in docs/06.
"""

import json
import re
import sqlite3

from app.features.findings.schemas import FindingIn
from app.shared.clock import utc_now_string
from app.shared.ids import make_id


def store_finding(conn: sqlite3.Connection, finding: dict) -> dict:
    model = FindingIn(**finding)
    if model.status == "rejected" and not model.rejectionReason:
        raise ValueError("a rejected finding needs a rejectionReason")
    row = conn.execute("SELECT COUNT(*) AS n FROM findings").fetchone()
    finding_id = make_id("F", row["n"] + 1)
    now = utc_now_string()
    conn.execute(
        "INSERT INTO findings (findingId, runId, title, description, assetHost, "
        "assetPort, assetProtocol, assetUrl, assetParameter, sources, cwe, cve, "
        "severity, status, rejectionReason, observation, aiInference, "
        "firstSeen, lastSeen) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, "
        "?, ?, ?, ?, ?)",
        (
            finding_id, model.runId, model.title, model.description,
            model.asset.host, model.asset.port, model.asset.protocol,
            model.asset.url, model.asset.parameter,
            json.dumps([s.model_dump() for s in model.sources]),
            json.dumps(model.cwe), json.dumps([c.model_dump() for c in model.cve]),
            model.severity, model.status, model.rejectionReason,
            model.observation, json.dumps(model.aiInference) if model.aiInference else None,
            now, now,
        ),
    )
    evidence_offset = conn.execute("SELECT COUNT(*) AS n FROM evidence").fetchone()["n"]
    for idx, ev in enumerate(model.evidence, start=evidence_offset + 1):
        conn.execute(
            "INSERT INTO evidence (evidenceId, findingId, runId, tool, rawRef, "
            "excerpt, capturedAt, sha256) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (make_id("E", idx), finding_id, ev.runId, ev.tool, ev.rawRef,
             ev.excerpt, ev.capturedAt, ev.sha256),
        )
    conn.commit()
    return get_finding(conn, finding_id)


def get_finding(conn: sqlite3.Connection, finding_id: str) -> dict:
    row = conn.execute(
        "SELECT * FROM findings WHERE findingId = ?", (finding_id,)
    ).fetchone()
    if not row:
        raise LookupError(f"no finding {finding_id}")
    asset = {"host": row["assetHost"], "port": row["assetPort"],
             "protocol": row["assetProtocol"], "url": row["assetUrl"],
             "parameter": row["assetParameter"]}
    out = {
        "findingId": row["findingId"], "runId": row["runId"],
        "title": row["title"], "description": row["description"],
        "asset": asset, "sources": json.loads(row["sources"]),
        "cwe": json.loads(row["cwe"]), "cve": json.loads(row["cve"]),
        "severity": row["severity"], "status": row["status"],
        "rejectionReason": row["rejectionReason"],
        "observation": row["observation"],
        "aiInference": json.loads(row["aiInference"]) if row["aiInference"] else None,
        "nvdCvssScore": row["nvdCvssScore"],
        "nvdDescription": row["nvdDescription"],
        "evidenceNotes": row["evidenceNotes"],
        "firstSeen": row["firstSeen"], "lastSeen": row["lastSeen"],
    }
    evidence_rows = conn.execute(
        "SELECT * FROM evidence WHERE findingId = ? ORDER BY evidenceId", (finding_id,)
    ).fetchall()
    out["evidence"] = [
        {"evidenceId": e["evidenceId"], "tool": e["tool"], "runId": e["runId"],
         "rawRef": e["rawRef"], "excerpt": e["excerpt"],
         "capturedAt": e["capturedAt"], "sha256": e["sha256"]}
        for e in evidence_rows
    ]
    return out


def _rule_title(title: str) -> str:
    """The title without its "(3 pages)" count."""
    return re.sub(r" \(\d+ (pages|paths)\)$", "", title)


# The same problem under two tools' rule ids.
_SAME_PROBLEM = [{("zap", "10098"), ("nikto", "999986")}]  # wildcard CORS


def _same_issue(title: str, sources: list, finding: dict) -> bool:
    new = (finding.get("sources") or [{}])[0]
    key = (new.get("tool"), str(new.get("ruleId")))
    old = {(s.get("tool"), str(s.get("ruleId"))) for s in sources}
    if key in old and _rule_title(title) == _rule_title(finding.get("title", "")):
        return True
    return any(key in group and key not in old and old & group for group in _SAME_PROBLEM)


def find_repeat(conn: sqlite3.Connection, finding: dict) -> str | None:
    """Id of an accepted finding in this run for the same problem on the same service."""
    if finding.get("status") == "rejected":
        return None
    asset = finding.get("asset") or {}
    rows = conn.execute(
        "SELECT findingId, title, sources FROM findings WHERE runId = ? AND status != 'rejected' "
        "AND assetHost = ? AND assetPort IS ?",
        (finding.get("runId"), asset.get("host"), asset.get("port")),
    )
    for row in rows:
        if _same_issue(row["title"], json.loads(row["sources"]), finding):
            return row["findingId"]
    return None


def add_source(conn: sqlite3.Connection, finding_id: str, finding: dict) -> None:
    """Record that a second tool saw this problem too, with its evidence.

    The same tool reporting again adds nothing.
    """
    model = FindingIn(**finding)
    row = conn.execute("SELECT sources FROM findings WHERE findingId = ?", (finding_id,)).fetchone()
    sources = json.loads(row["sources"])
    new = [s.model_dump() for s in model.sources
           if s.tool not in {old["tool"] for old in sources}]
    if not new:
        return
    conn.execute("UPDATE findings SET sources = ?, lastSeen = ? WHERE findingId = ?",
                 (json.dumps(sources + new), utc_now_string(), finding_id))
    offset = conn.execute("SELECT COUNT(*) AS n FROM evidence").fetchone()["n"]
    for idx, ev in enumerate(model.evidence, start=offset + 1):
        conn.execute(
            "INSERT INTO evidence (evidenceId, findingId, runId, tool, rawRef, "
            "excerpt, capturedAt, sha256) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (make_id("E", idx), finding_id, ev.runId, ev.tool, ev.rawRef,
             ev.excerpt, ev.capturedAt, ev.sha256))
    conn.commit()


def raw_excerpt(conn: sqlite3.Connection, evidence_id: str) -> dict:
    """One evidence record with its raw reference, for the checker and drawer."""
    row = conn.execute(
        "SELECT * FROM evidence WHERE evidenceId = ?", (evidence_id,)
    ).fetchone()
    if not row:
        raise LookupError(f"no evidence {evidence_id}")
    return dict(row)


def count_findings(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT COUNT(*) AS n FROM findings").fetchone()["n"]
