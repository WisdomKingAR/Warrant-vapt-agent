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
from app.features.planner.api import list_steps
from app.features.runs.adapters import ADAPTERS, TIMEOUTS, stop_scanners
from app.features.runs.loop import build_run_state
from app.features.runs.resume import ResumeError, resume_run
from app.features.runs.service import create_run, execute_action, stop_run
from app.features.scope.api import scope_record
from app.features.gateway.service import ActionGate, TaintMarker
from app.features.approvals.service import ApprovalQueue
from app.shared.clock import utc_now_string
from app.shared.db import get_conn
from app.shared.reach import silent_services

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


def _refuse_if_silent(scope_id: str) -> None:
    """A live scan of an app that is not running only produces empty results."""
    conn = get_conn()
    try:
        targets = scope_record(conn, scope_id)["targets"]
    except LookupError:
        return  # create() answers this with a 404
    finally:
        conn.close()
    silent = silent_services(targets)
    if silent:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"error": "targetNotAnswering", "message":
                    f"Nothing answers at {', '.join(silent)}. Start the app, then try again."},
        )


@router.post("/", status_code=status.HTTP_201_CREATED)
async def create(body: CreateRunRequest) -> dict:
    """Create a new run. Returns runId, status, and mode."""
    if body.mode == "LIVE":
        await run_in_threadpool(_refuse_if_silent, body.scopeId)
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
        if row["status"] not in ("running", "held"):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": "runNotRunning", "status": row["status"]},
            )
        result = stop_run(conn, run_id, reason=body.reason)
    finally:
        conn.close()
    await run_in_threadpool(stop_scanners, run_id)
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
        if result["status"] == "held":
            conn.execute("UPDATE runs SET status = 'held' WHERE runId = ?", (run_id,))
            conn.commit()
    finally:
        conn.close()
    return result


def close_interrupted_runs(conn: sqlite3.Connection) -> None:
    """A run still "running" at startup lost its worker. Paused runs can resume."""
    conn.execute(
        "UPDATE runs SET status = 'stopped', stopReason = 'backendRestarted', endedAt = ? "
        "WHERE status = 'running'", (utc_now_string(),),
    )
    conn.commit()


@router.get("/active", status_code=status.HTTP_200_OK)
async def active() -> dict:
    """The newest run that is working or waiting, so it can always be reached."""
    conn = get_conn()
    try:
        row = conn.execute(
            "SELECT runId FROM runs WHERE status IN ('running', 'held') "
            "ORDER BY runId DESC LIMIT 1"
        ).fetchone()
    finally:
        conn.close()
    return {"runId": row["runId"] if row else None}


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
        state = build_run_state(conn, run_id, row["scopeId"])
        run_dict["plannedSteps"] = [
            {"tool": tool, "profile": profile, "target": target, "limitSeconds": TIMEOUTS.get(tool)}
            for tool, profile, target in list_steps(state)] if row["mode"] != "IMPORT" else []
    finally:
        conn.close()
    return run_dict


@router.post("/{run_id}/loop", status_code=status.HTTP_202_ACCEPTED)
async def start_loop(run_id: str) -> dict:
    """Start the autonomous planning loop for a run (synchronous for P0 demo).

    In production this would be a background task. For P0, it runs synchronously
    and returns when the loop stops. Labelled: partial implementation.
    """
    from app.features.runs.loop import run_loop

    scope_id = _scope_for(run_id, "running")
    stop_reason = await _run_in_worker(run_id, scope_id, run_loop)
    return {"runId": run_id, "stopReason": stop_reason}


@router.post("/{run_id}/resume", status_code=status.HTTP_202_ACCEPTED)
async def resume(run_id: str) -> dict:
    """Continue a held run after the human approved or rejected the action."""
    scope_id = _scope_for(run_id, "held")
    try:
        stop_reason = await _run_in_worker(run_id, scope_id, resume_run)
    except ResumeError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"error": "cannotResume", "message": str(exc)},
        ) from exc
    return {"runId": run_id, "stopReason": stop_reason}


def _scope_for(run_id: str, expected: str) -> str:
    conn = get_conn()
    try:
        row = conn.execute(
            "SELECT scopeId, status FROM runs WHERE runId = ?", (run_id,)
        ).fetchone()
    finally:
        conn.close()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "runNotFound", "runId": run_id},
        )
    if row["status"] != expected:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"error": "runNotRunning" if expected == "running" else "cannotResume",
                    "status": row["status"]},
        )
    return row["scopeId"]


async def _run_in_worker(run_id: str, scope_id: str, work) -> str:
    """Run the blocking loop in a thread with its own database connection."""
    from app.features.runs.events import WebSocketSink

    sink = WebSocketSink(run_id, loop=asyncio.get_running_loop())

    def _work() -> str:
        # The loop blocks, so it gets its own connection in a worker thread;
        # that keeps the event loop free to deliver WebSocket events.
        worker = get_conn()
        try:
            gate = ActionGate(worker, scope_id=scope_id, taints=TaintMarker())
            approvals = ApprovalQueue(worker)
            return work(
                worker, run_id, scope_id, gate, approvals,
                adapters=ADAPTERS, sink=sink,
            )
        except ResumeError:
            raise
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

    return await run_in_threadpool(_work)



