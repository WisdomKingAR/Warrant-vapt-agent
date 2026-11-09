"""Findings HTTP router â€” GET/PATCH findings."""

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field, model_validator
from typing import Any, Dict, List, Optional

from app.features.findings.service import count_findings, get_finding, store_finding
from app.shared.db import get_conn

router = APIRouter(prefix="/findings", tags=["findings"])


class PatchFindingRequest(BaseModel):
    field: str = Field(..., pattern="^(severity|status)$")
    value: str = Field(..., min_length=1, max_length=64)
    reason: str = Field(..., min_length=1, max_length=500)

    @model_validator(mode="after")
    def validate_value(self):
        allowed = {"severity": {"info", "low", "medium", "high", "critical"},
                   "status": {"suspected", "confirmed", "rejected"}}
        if self.value not in allowed[self.field]:
            raise ValueError(f"value is invalid for {self.field}")
        return self


@router.get("/", status_code=status.HTTP_200_OK)
async def list_findings(
    runId: Optional[str] = None,
    severity: Optional[str] = None,
    status_filter: Optional[str] = None,
) -> dict:
    conn = get_conn()
    try:
        query = "SELECT * FROM findings WHERE 1=1"
        params: list = []
        if runId:
            query += " AND runId = ?"
            params.append(runId)
        if severity:
            query += " AND severity = ?"
            params.append(severity)
        if status_filter:
            query += " AND status = ?"
            params.append(status_filter)
        query += " ORDER BY firstSeen DESC"
        rows = conn.execute(query, params).fetchall()
        import json
        findings = []
        for r in rows:
            findings.append({
                "findingId": r["findingId"], "runId": r["runId"],
                "title": r["title"], "severity": r["severity"],
                "status": r["status"], "assetHost": r["assetHost"],
                "assetPort": r["assetPort"], "firstSeen": r["firstSeen"],
                "rejectionReason": r["rejectionReason"],
            })
    finally:
        conn.close()
    return {"findings": findings, "total": len(findings)}


@router.get("/{finding_id}", status_code=status.HTTP_200_OK)
async def get_one(finding_id: str) -> dict:
    conn = get_conn()
    try:
        try:
            result = get_finding(conn, finding_id)
        except LookupError:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "findingNotFound", "findingId": finding_id},
            )
    finally:
        conn.close()
    return result


@router.patch("/{finding_id}", status_code=status.HTTP_200_OK)
async def patch_finding(finding_id: str, body: PatchFindingRequest) -> dict:
    """Analyst override for severity or status. Reason required."""
    conn = get_conn()
    try:
        row = conn.execute(
            "SELECT findingId FROM findings WHERE findingId = ?", (finding_id,)
        ).fetchone()
        if row is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "findingNotFound", "findingId": finding_id},
            )
        from app.shared.clock import utc_now_string
        if body.field == "status" and body.value == "rejected":
            conn.execute(
                "UPDATE findings SET status = ?, rejectionReason = ?, lastSeen = ? WHERE findingId = ?",
                (body.value, body.reason, utc_now_string(), finding_id),
            )
        else:
            conn.execute(
                f"UPDATE findings SET {body.field} = ?, lastSeen = ? WHERE findingId = ?",
                (body.value, utc_now_string(), finding_id),
            )
        conn.commit()
        from app.features.audit.api import record_entry
        record_entry(conn, actor="analyst", event="findingPatched",
                     payload={"findingId": finding_id, "field": body.field,
                              "value": body.value, "reason": body.reason})
        result = get_finding(conn, finding_id)
    finally:
        conn.close()
    return result


