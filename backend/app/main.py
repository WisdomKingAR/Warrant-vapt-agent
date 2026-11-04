"""Warrant backend entry, docs/12 step D1.

Startup sequence:
1. Connect SQLite, create tables.
2. Issue human token, print to terminal.
3. Mount feature routers under /api.
4. Mount human-only router under /api/human (token dependency).
5. Mount WebSocket at /ws/runs/{run_id}.
6. CORS: localhost:3000 only.
7. Rate limiting: simple in-process counter middleware (IP-based).
"""

import os
import time
from collections import defaultdict
from contextlib import asynccontextmanager
from typing import Dict

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.features.approvals.human_router import router as human_approvals_router
from app.features.approvals.human_router import set_human_token
from app.features.approvals.router import router as approvals_router
from app.features.approvals.service import ApprovalQueue
from app.features.audit.router import router as audit_router
from app.features.evidence.router import router as evidence_router
from app.features.findings.router import router as findings_router
from app.features.integrations.router import router as integrations_router
from app.features.reports.router import router as reports_router
from app.features.planner.router import router as planner_router
from app.features.runs.events import manager as run_event_manager
from app.features.runs.router import router as runs_router
from app.features.scope.router import router as scope_router
from app.shared.db import get_conn, create_tables

# ---- Rate limit state (in-process, per IP, reset each minute) --------------- #

_RATE_LIMIT_WINDOW = 60  # seconds
_RATE_LIMITS: Dict[str, Dict] = {}  # {ip: {count: int, window_start: float}}

_LIMITS_BY_PREFIX = {
    "/api/human": 20,
    "/api/planner": 20,
    "/api/runs": 30,
    "/api/findings": 60,
    "/api/scope": 30,
    "/api/audit": 60,
    "/api/approvals": 60,
    "/api/evidence": 60,
    "/api/integrations": 120,
}
_DEFAULT_LIMIT = 60


def _get_limit(path: str) -> int:
    for prefix, limit in _LIMITS_BY_PREFIX.items():
        if path.startswith(prefix):
            return limit
    return _DEFAULT_LIMIT


# ---- Startup / shutdown ----------------------------------------------------- #

@asynccontextmanager
async def lifespan(app: FastAPI):
    conn = get_conn()
    create_tables(conn)
    queue = ApprovalQueue(conn)
    token = queue.issue_token()
    set_human_token(token)
    print(f"\n[Warrant] Human token: {token}\n", flush=True)
    conn.close()
    yield


# ---- App -------------------------------------------------------------------- #

app = FastAPI(title="Warrant API", version="0.1.0", lifespan=lifespan)

# CORS goes LAST so it wraps everything, including 429 and 500 replies.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Rate limiting middleware.
_RATE_LIMITS: Dict[tuple, Dict] = {}

@app.middleware("http")
async def rate_limit(request: Request, call_next):
    path = request.url.path
    if request.method == "OPTIONS" or path == "/health":
        return await call_next(request)
    ip = request.client.host if request.client else "unknown"
    prefix = next((p for p in _LIMITS_BY_PREFIX if path.startswith(p)), "other")
    now = time.time()
    bucket = _RATE_LIMITS.setdefault((ip, prefix), {"count": 0, "window_start": now})
    if now - bucket["window_start"] > _RATE_LIMIT_WINDOW:
        bucket["count"] = 0
        bucket["window_start"] = now
    bucket["count"] += 1
    limit = _get_limit(path) * 10  # local tool, one analyst
    if bucket["count"] > limit:
        return JSONResponse(status_code=429, content={"error": "rateLimited", "message": f"limit {limit} per minute"})
    try:
        return await call_next(request)
    except Exception:
        return JSONResponse(status_code=500, content={"error": "internalError", "message": "an unexpected error occurred"})


# Mount all feature routers under /api.
app.include_router(scope_router, prefix="/api")
app.include_router(runs_router, prefix="/api")
app.include_router(planner_router, prefix="/api")
app.include_router(findings_router, prefix="/api")
app.include_router(evidence_router, prefix="/api")
app.include_router(approvals_router, prefix="/api")
app.include_router(audit_router, prefix="/api")
app.include_router(integrations_router, prefix="/api")
app.include_router(reports_router, prefix="/api")
app.include_router(human_approvals_router, prefix="/api")


# ---- WebSocket -------------------------------------------------------------- #

@app.websocket("/ws/runs/{run_id}")
async def ws_run_events(websocket: WebSocket, run_id: str):
    """Stream run events to the frontend. Each message is a JSON-encoded event dict."""
    await run_event_manager.connect(run_id, websocket)
    try:
        await websocket.send_json({"type": "connected", "runId": run_id})
        while True:
            # Keepalive only; the run loop pushes events through WebSocketSink.
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        pass
    finally:
        run_event_manager.disconnect(run_id, websocket)


# ---- Health ----------------------------------------------------------------- #

@app.get("/health")
async def health() -> dict:
    """Process health check."""
    return {"status": "ok", "service": "warrant-backend"}


# ---- Global error envelope -------------------------------------------------- #

@app.exception_handler(Exception)
async def _unhandled(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"error": "internalError", "message": "an unexpected error occurred"},
    )

