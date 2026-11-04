"""Human-only approvals router — POST /human/approvals/{id}/decision.

Mounted separately at /human. Requires X-Human-Token header that matches the
token printed to terminal at startup. This is the only place approve/reject
controls exist in the backend.
"""

import os

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, Field

from app.features.approvals.service import ApprovalQueue
from app.shared.db import connect

router = APIRouter(prefix="/human/approvals", tags=["human-approvals"])

# The singleton token is set at startup by main.py and read here.
_HUMAN_TOKEN: str = ""


def set_human_token(token: str) -> None:
    global _HUMAN_TOKEN
    _HUMAN_TOKEN = token


def _verify_token(x_human_token: str = Header(..., alias="X-Human-Token")) -> str:
    if not _HUMAN_TOKEN or x_human_token != _HUMAN_TOKEN:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "invalidToken", "message": "human token required"},
        )
    return x_human_token


class DecisionRequest(BaseModel):
    decision: str = Field(..., pattern="^(approve|reject)$")
    reason: str = Field(..., min_length=1, max_length=500)


@router.post("/{approval_id}/decision", status_code=status.HTTP_200_OK,
             dependencies=[Depends(_verify_token)])
async def decide(approval_id: str, body: DecisionRequest) -> dict:
    """Approve or reject a held action. Human token required in X-Human-Token."""
    conn = connect()
    try:
        row = conn.execute(
            "SELECT * FROM approvals WHERE approvalId = ?", (approval_id,)
        ).fetchone()
        if row is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "approvalNotFound", "approvalId": approval_id},
            )
        queue = ApprovalQueue(conn)
        # Restore the token so decide() can verify internally if needed
        queue._token = _HUMAN_TOKEN
        result = queue.decide(
            approval_id=approval_id,
            token=_HUMAN_TOKEN,
            decision=body.decision,
            reason=body.reason,
        )
    finally:
        conn.close()
    return result
