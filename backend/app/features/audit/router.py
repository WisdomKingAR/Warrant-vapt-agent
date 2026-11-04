"""Audit HTTP router â€” GET /audit, GET /audit/verify."""

from fastapi import APIRouter, HTTPException, status

from app.features.audit.service import verify_chain
from app.shared.db import get_conn

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("/", status_code=status.HTTP_200_OK)
async def list_audit(runId: str = None, limit: int = 100) -> dict:
    conn = get_conn()
    try:
        query = "SELECT * FROM auditEntries"
        params: list = []
        if runId:
            query += " WHERE payload LIKE ?"
            params.append(f"%{runId}%")
        query += " ORDER BY seq DESC LIMIT ?"
        params.append(min(limit, 500))
        rows = conn.execute(query, params).fetchall()
    finally:
        conn.close()
    return {"entries": [dict(r) for r in rows], "total": len(rows)}


@router.get("/verify", status_code=status.HTTP_200_OK)
async def verify() -> dict:
    """Verify the hash chain integrity. Returns firstBrokenSeq if chain is broken."""
    conn = get_conn()
    try:
        result = verify_chain(conn)
    finally:
        conn.close()
    return result


