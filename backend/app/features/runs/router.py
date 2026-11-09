"""HTTP router for /runs â€” create, stop, execute actions, and poll status.

Docs reference: docs/12 step 3.1, docs/06 error shape.
Rate limiting: 30 requests per minute per IP on write routes.
"""

import asyncio
import sqlite3
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, status
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

import logging

from app.features.audit.api import record_entry
from app.features.runs.adapters import ADAPTERS
from app.features.runs.service import create_run, execute_action, stop_run
from app.features.gateway.service import ActionGate, TaintMarker
from app.features.approvals.service import ApprovalQueue
from app.shared.clock import utc_now_string
from app.shared.db import get_conn

logger = logging.getLogger("warrant.runs")
router = APIRouter(prefix="/runs", tags=["runs"])


# ---- Request / response schemas ------------------------------------------ #


class CreateRunRequest(BaseModel):
    scopeId: str = Field(..., min_length=1, max_length=64)
    request: str = Field(..., min_length=1, max_length=2000)
    mode: str = Field(default="REPLAY", pattern="^(LIVE|REPLAY|IMPORT)$")


class StopRunRequest(BaseModel):
    reason: str = Field(default="analystStopped", max_length=200)


class ExecuteActionRequest(BaseModel):
    tool: str = Field(..., min_length=1, max_length=32)
    target: str = Field(..., min_length=1, max_length=512)
    profile: str = Field(..., min_length=1, max_length=64)
    parameters: Optional[Dict[str, Any]] = Field(default_factory=dict)


# ---- Routes ---------------------------------------------------------------- #


@router.post("/", status_code=status.HTTP_201_CREATED)
async def create(body: CreateRunRequest) -> dict:
    """Create a new run. Returns runId, status, and mode."""
    conn = get_conn()
    try:
        # Scope must exist; fail fast with a clear 404 if not.
        row = conn.execute(
            "SELECT scopeId FROM scopes WHERE scopeId = ?", (body.scopeId,)
        ).fetchone()
        if row is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "scopeNotFound", "scopeId": body.scopeId},
            )
        result = create_run(
            conn, scopeId=body.scopeId, request=body.request, mode=body.mode
        )
    finally:
        conn.close()
    return result


@router.post("/{run_id}/stop", status_code=status.HTTP_200_OK)
async def stop(run_id: str, body: StopRunRequest) -> dict:
    """Stop a running run."""
    conn = get_conn()
    try:
        row = conn.execute(
            "SELECT runId, status FROM runs WHERE runId = ?", (run_id,)
        ).fetchone()
        if row is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "runNotFound", "runId": run_id},
            )
        if row["status"] not in ("running",):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": "runNotRunning", "status": row["status"]},
            )
        result = stop_run(conn, run_id, reason=body.reason)
    finally:
        conn.close()
    return result


@router.post("/{run_id}/actions", status_code=status.HTTP_201_CREATED)
async def execute(run_id: str, body: ExecuteActionRequest) -> dict:
    """Execute one action inside an existing run.

    The gateway and approvals queue are constructed fresh per request; adapters
    are empty in this thin HTTP layer (the planner loop wires real adapters at
    runtime). To run an adapter over HTTP you must POST an action through the
    run loop, not call adapters directly.
    """
    conn = get_conn()
    try:
        row = conn.execute(
            "SELECT runId, scopeId, status FROM runs WHERE runId = ?", (run_id,)
        ).fetchone()
        if row is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "runNotFound", "runId": run_id},
            )
        if row["status"] not in ("running",):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": "runNotRunning", "status": row["status"]},
            )
        gate = ActionGate(conn, scope_id=row["scopeId"], taints=TaintMarker())
        approvals = ApprovalQueue(conn)
        action = {
            "tool": body.tool,
            "target": body.target,
            "profile": body.profile,
            "parameters": body.parameters or {},
        }
        result = execute_action(
            conn,
            runId=run_id,
            action=action,
            gate=gate,
            adapters=ADAPTERS,
            approvals=approvals,
        )
    finally:
        conn.close()
    return result


@router.get("/{run_id}", status_code=status.HTTP_200_OK)
async def get_run(run_id: str) -> dict:
    """Return run row with its actions list."""
    conn = get_conn()
    try:
        row = conn.execute(
            "SELECT * FROM runs WHERE runId = ?", (run_id,)
        ).fetchone()
        if row is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "runNotFound", "runId": run_id},
            )
        actions = conn.execute(
            "SELECT * FROM actions WHERE runId = ? ORDER BY actionId", (run_id,)
        ).fetchall()
        run_dict = dict(row)
        run_dict["actions"] = [dict(a) for a in actions]
    finally:
        conn.close()
    return run_dict


@router.post("/{run_id}/loop", status_code=status.HTTP_202_ACCEPTED)
async def start_loop(run_id: str) -> dict:
    """Start the autonomous planning loop for a run (synchronous for P0 demo).

    In production this would be a background task. For P0, it runs synchronously
    and returns when the loop stops. Labelled: partial implementation.
    """
    from app.features.runs.events import WebSocketSink
    from app.features.runs.loop import run_loop

    conn = get_conn()
    try:
        row = conn.execute(
            "SELECT runId, scopeId, status FROM runs WHERE runId = ?", (run_id,)
        ).fetchone()
        if row is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "runNotFound", "runId": run_id},
            )
        if row["status"] != "running":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": "runNotRunning", "status": row["status"]},
            )
        scope_id = row["scopeId"]
    finally:
        conn.close()

    sink = WebSocketSink(run_id, loop=asyncio.get_running_loop())

    def _work() -> str:
        # The loop blocks, so it gets its own connection in a worker thread;
        # that keeps the event loop free to deliver WebSocket events.
        worker = get_conn()
        try:
            gate = ActionGate(worker, scope_id=scope_id, taints=TaintMarker())
            approvals = ApprovalQueue(worker)
            return run_loop(
                worker, run_id, scope_id, gate, approvals,
                adapters=ADAPTERS, sink=sink,
            )
        except Exception as exc:  # noqa: BLE001
            # Without this the run stays "running" forever and the UI polls a
            # run that will never finish. Record why instead.
            logger.exception("Run loop crashed for %s", run_id)
            detail = f"{type(exc).__name__}: {str(exc)[:300]}"
            worker.execute(
                "UPDATE runs SET status = 'stopped', stopReason = 'loopError', "
                "stopDetail = ?, endedAt = ? WHERE runId = ? AND status = 'running'",
                (detail, utc_now_string(), run_id),
            )
            worker.commit()
            record_entry(worker, actor="loop", event="runStopped",
                         payload={"runId": run_id, "reason": "loopError", "detail": detail})
            sink.emit({"type": "runStopped", "runId": run_id,
                       "stopReason": "loopError", "stopDetail": detail})
            return "loopError"
        finally:
            worker.close()

    stop_reason = await run_in_threadpool(_work)
    return {"runId": run_id, "stopReason": stop_reason}



