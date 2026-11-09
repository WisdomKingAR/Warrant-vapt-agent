"""HTTP access to stored one round debate results."""

import json

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import JSONResponse

from app.features.debate.api import debate_finding
from app.features.debate.schemas import DebateFinding
from app.features.findings.api import get_finding
from app.shared.clock import utc_now_string
from app.shared.db import get_conn
from app.shared.ids import make_id

router = APIRouter(prefix="/debate", tags=["debate"])


@router.get("/{finding_id}")
async def get_result(finding_id: str) -> dict:
    conn = get_conn()
    try:
        row = conn.execute(
            "SELECT result FROM debateResults WHERE findingId = ?", (finding_id,)
        ).fetchone()
        if row is None:
            raise HTTPException(404, detail={"error": "debateNotFound", "findingId": finding_id})
        return json.loads(row["result"])
    finally:
        conn.close()


@router.post("/{finding_id}/run", status_code=status.HTTP_201_CREATED)
async def run_debate(finding_id: str):
    conn = get_conn()
    try:
        existing = conn.execute(
            "SELECT result FROM debateResults WHERE findingId = ?", (finding_id,)
        ).fetchone()
        if existing:
            return JSONResponse(status_code=200, content=json.loads(existing["result"]))
        try:
            finding = get_finding(conn, finding_id)
        except LookupError as exc:
            raise HTTPException(404, detail={"error": "findingNotFound", "findingId": finding_id}) from exc
        if finding["status"] == "rejected":
            raise HTTPException(409, detail={"error": "findingRejected", "findingId": finding_id})
        evidence = finding.get("evidence", [])
        item = DebateFinding(
            findingId=finding_id,
            title=finding["title"],
            severity=finding["severity"],
            description=finding.get("description") or "",
            assetHost=(finding.get("asset") or {}).get("host") or "",
            assetUrl=(finding.get("asset") or {}).get("url") or "",
            observation=finding.get("observation") or "",
            evidenceExcerpts=[entry["excerpt"] for entry in evidence],
            evidenceIds=[entry["evidenceId"] for entry in evidence],
        )
        try:
            result = debate_finding(item)
        except RuntimeError as exc:
            raise HTTPException(
                503, detail={"error": "replayMiss", "message": "No recorded debate response matches this finding."}
            ) from exc
        if result is None:
            raise HTTPException(409, detail={"error": "severityBelowThreshold"})
        payload = result.model_dump(mode="json")
        conn.execute(
            "INSERT INTO debateResults (debateResultId, findingId, result, createdAt) VALUES (?, ?, ?, ?)",
            (make_id("D", conn.execute("SELECT COUNT(*) AS n FROM debateResults").fetchone()["n"] + 1),
             finding_id, json.dumps(payload), utc_now_string()),
        )
        conn.commit()
        return payload
    finally:
        conn.close()
