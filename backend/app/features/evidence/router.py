"""Evidence HTTP router â€” GET /evidence/{evidenceId}."""

from fastapi import APIRouter, HTTPException, status

from app.features.findings.service import raw_excerpt
from app.shared.db import get_conn

router = APIRouter(prefix="/evidence", tags=["evidence"])


@router.get("/{evidence_id}", status_code=status.HTTP_200_OK)
async def get_evidence(evidence_id: str) -> dict:
    conn = get_conn()
    try:
        try:
            result = raw_excerpt(conn, evidence_id)
        except LookupError:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "evidenceNotFound", "evidenceId": evidence_id},
            )
    finally:
        conn.close()
    return result


