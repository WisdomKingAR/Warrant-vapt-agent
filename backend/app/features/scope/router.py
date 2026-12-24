"""Scope HTTP router â€” POST /scope, GET /scope/{scopeId}."""

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional

from app.features.scope.api import check_target, register_scope, scope_record
from app.shared.db import get_conn

router = APIRouter(prefix="/scope", tags=["scope"])


class RegisterScopeRequest(BaseModel):
    targets: List[str] = Field(..., min_length=1, max_length=50)
    exclusions: List[str] = Field(default_factory=list)
    assetImpact: Dict[str, Any] = Field(default_factory=dict)
    allowedTools: List[str] = Field(default_factory=list)
    rateLimits: Dict[str, Any] = Field(default_factory=dict)


class CheckTargetRequest(BaseModel):
    scopeId: str
    target: str = Field(..., min_length=1, max_length=512)


# P0 has no authentication, so the actor is a constant system label written
# to the audit trail for the scopeRegistered event.
_SCOPE_ACTOR = "analyst"


@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_scope(body: RegisterScopeRequest) -> dict:
    conn = get_conn()
    try:
        # Runs re-read the single scope row at every step, so changing it now
        # would point an active scan at the new target.
        busy = conn.execute(
            "SELECT runId FROM runs WHERE status IN ('running', 'held') LIMIT 1"
        ).fetchone()
        if busy:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": "scanActive", "message":
                        f"Scan {busy['runId']} is still active. Stop it on the Scan step first."},
            )
        try:
            result = register_scope(
                conn,
                targets=body.targets,
                exclusions=body.exclusions,
                assetImpact=body.assetImpact,
                allowedTools=body.allowedTools,
                rateLimits=body.rateLimits,
                actor=_SCOPE_ACTOR,
            )
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail={"error": "invalidScope", "message": str(exc)},
            ) from exc
    finally:
        conn.close()
    return result


@router.get("/{scope_id}", status_code=status.HTTP_200_OK)
async def get_scope(scope_id: str) -> dict:
    conn = get_conn()
    try:
        row = scope_record(conn, scope_id)
    except LookupError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "scopeNotFound", "scopeId": scope_id},
        )
    finally:
        conn.close()
    return row


@router.post("/check", status_code=status.HTTP_200_OK)
async def check(body: CheckTargetRequest) -> dict:
    conn = get_conn()
    try:
        result = check_target(conn, body.scopeId, body.target)
    except LookupError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "scopeNotFound", "scopeId": body.scopeId},
        )
    except (OSError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"error": "invalidTarget", "message": "Target must be a valid IP, network, or resolvable hostname."},
        ) from exc
    finally:
        conn.close()
    return result


