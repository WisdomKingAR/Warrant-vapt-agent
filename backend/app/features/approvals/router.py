"""Approvals HTTP router â€” list pending, analyst view only.

The human decision route is in human_router.py and mounted separately
with a token dependency. No decision logic lives here.
"""

from fastapi import APIRouter, HTTPException, status

from app.features.approvals.service import ApprovalQueue
from app.shared.db import get_conn

router = APIRouter(prefix="/approvals", tags=["approvals"])


@router.get("/", status_code=status.HTTP_200_OK)
async def list_approvals() -> dict:
    conn = get_conn()
    try:
        queue = ApprovalQueue(conn)
        items = queue.pending()
    finally:
        conn.close()
    return {"approvals": items}


@router.get("/{approval_id}", status_code=status.HTTP_200_OK)
async def get_approval(approval_id: str) -> dict:
    conn = get_conn()
    try:
        row = conn.execute(
            "SELECT * FROM approvals WHERE approvalId = ?", (approval_id,)
        ).fetchone()
        if row is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "approvalNotFound", "approvalId": approval_id},
            )
    finally:
        conn.close()
    return dict(row)


