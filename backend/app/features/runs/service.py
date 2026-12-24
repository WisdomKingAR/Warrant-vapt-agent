"""Run lifecycle and the single action executor, docs/12 step 3.1.

One action at a time, per docs/03 section 4. The runs feature is the only
orchestrator per docs/12 section 2 rule 2, so it is the one that writes the
tool run entries the docs/07 promise to the audit chain (session plan note:
adapters depend on shared only; this file closes that loop cleanly).

Adapter contract, docs/05 section 1: a run(action) callable returning a dict
with status (done, failed, timedOut), optional rawFilePath and sha256,
exitCode, findings list, error text. Transport to the browser arrives over
WebSocket in a later step; here events go to any EventSink, which tests and
the future WS layer implement.
"""

import json
import sqlite3
from typing import Callable, Dict, Optional

from app.features.audit.api import record_entry
from app.features.gateway.service import ActionGate
from app.features.gateway.api import PROFILES
from app.features.approvals.service import ApprovalQueue
from app.features.adapters.capture.recorder import TrafficCapture
from app.shared.clock import utc_now_string
from app.shared.watch import TargetWatch
from app.shared.ids import make_id

RESOLVER_PARAM = "resolver"


class EventSink:
    """Any object with emit(event dict). The WebSocket layer adds one later."""

    def emit(self, event: dict) -> None:
        raise NotImplementedError


_STOPPED = "The run was stopped, so this step did not finish."


def create_run(conn: sqlite3.Connection, *, scopeId: str, request: str,
               mode: str, sink: Optional[EventSink] = None) -> dict:
    """Insert the run row and emit runStarted."""
    row = conn.execute("SELECT COUNT(*) AS n FROM runs").fetchone()
    run_id = make_id("R", row["n"] + 1)
    conn.execute(
        "INSERT INTO runs (runId, scopeId, request, mode, status, startedAt) "
        "VALUES (?, ?, ?, ?, 'running', ?)",
        (run_id, scopeId, request, mode, utc_now_string()),
    )
    conn.commit()
    record_entry(conn, actor="analyst", event="runStarted",
                 payload={"runId": run_id, "scopeId": scopeId, "mode": mode})
    if sink:
        sink.emit({"type": "runStarted", "runId": run_id, "mode": mode,
                   "scopeSummary": {"scopeId": scopeId}})
    return {"runId": run_id, "status": "running", "mode": mode}


def stop_run(conn: sqlite3.Connection, run_id: str, *, reason: str) -> dict:
    conn.execute(
        "UPDATE runs SET status = 'stopped', stopReason = ?, endedAt = ? WHERE runId = ?",
        (reason, utc_now_string(), run_id),
    )
    conn.commit()
    record_entry(conn, actor="analyst", event="runStopped",
                 payload={"runId": run_id, "reason": reason})
    return {"runId": run_id, "stopReason": reason}


def _action_id(conn: sqlite3.Connection, run_id: str) -> str:
    # actionId is a global primary key, so number across all runs. Counting
    # per run made the second run's first action collide with A-0001.
    row = conn.execute("SELECT COUNT(*) AS n FROM actions").fetchone()
    return make_id("A", row["n"] + 1)


def _save_plan(conn: sqlite3.Connection, action_id: str, action: dict) -> None:
    """Keep the planner's reasons on the action row so the plan stays visible."""
    based_on = action.get("basedOn")
    conn.execute(
        "UPDATE actions SET rationale = ?, basedOn = ?, expectedEvidence = ? WHERE actionId = ?",
        (action.get("rationale") or None,
         json.dumps(based_on) if based_on else None,
         action.get("expectedEvidence") or None,
         action_id),
    )


def execute_action(
    conn: sqlite3.Connection,
    *,
    runId: str,
    action: dict,
    gate: ActionGate,
    adapters: Dict[str, Callable],
    approvals: ApprovalQueue,
    sink: Optional[EventSink] = None,
    resolver=None,
    step: int = 1,
) -> dict:
    """Gate one proposal, then run it only when gate said ALLOW. Nothing else."""
    tool = action.get("tool")
    target = action.get("target")
    profile = action.get("profile")
    parameters = action.get("parameters") or {}
    action_id = _action_id(conn, runId)
    decision = gate.decide(tool, target, profile, parameters, resolver=resolver)
    action_hash = decision["actionHash"]

    if decision["decision"] == "DENY":
        conn.execute(
            "INSERT INTO actions (actionId, runId, tool, target, profile, "
            "parameters, actionHash, gateDecision, gateReason, status, error) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, 'DENY', ?, 'denied', ?)",
            (action_id, runId, tool, target, profile, json.dumps(parameters),
             action_hash, decision["reason"], decision["reason"]),
        )
        _save_plan(conn, action_id, action)
        conn.commit()
        return {"actionId": action_id, "status": "denied",
                "reason": decision["reason"]}

    if decision["decision"] == "HOLD":
        conn.execute(
            "INSERT INTO actions (actionId, runId, tool, target, profile, "
            "parameters, actionHash, gateDecision, gateReason, status) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, 'HOLD', ?, 'held')",
            (action_id, runId, tool, target, profile, json.dumps(parameters),
             action_hash, decision["reason"]),
        )
        held = approvals.create_held(
            runId=runId, actionId=action_id, tool=tool, target=target,
            profile=profile, actionHash=action_hash,
        )
        _save_plan(conn, action_id, action)
        conn.commit()
        if sink:
            sink.emit({"type": "approvalRequested", "approvalId": held.get("approvalId"),
                       "actionSummary": f"{tool} {profile} {target}"})
        return {"actionId": action_id, "status": "held",
                "reason": decision["reason"]}

    conn.execute(
        "INSERT INTO actions (actionId, runId, tool, target, profile, "
        "parameters, actionHash, gateDecision, gateReason, status) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, 'ALLOW', ?, 'running')",
        (action_id, runId, tool, target, profile, json.dumps(parameters),
         action_hash, decision["reason"]),
    )
    _save_plan(conn, action_id, action)
    conn.commit()
    return run_adapter(
        conn, action_id=action_id, runId=runId, tool=tool, target=target,
        profile=profile, parameters=parameters, gate=gate, adapters=adapters,
        sink=sink, step=step,
    )


def run_adapter(
    conn: sqlite3.Connection,
    *,
    action_id: str,
    runId: str,
    tool: str,
    target: str,
    profile: str,
    parameters: dict,
    gate: ActionGate,
    adapters: Dict[str, Callable],
    sink: Optional[EventSink] = None,
    step: int = 1,
) -> dict:
    """Run an action row the gate or the human has already cleared."""
    # Per docs/05, no adapter for an unknown or unregistered tool, so the
    # failure path is executed honestly instead of inventing a run.
    adapter = adapters.get(tool)
    if adapter is None:
        conn.execute(
            "UPDATE actions SET status = 'failed', error = ? WHERE actionId = ?",
            ("no adapter registered for tool", action_id),
        )
        conn.commit()
        return {"actionId": action_id, "status": "failed",
                "error": "no adapter registered for tool"}

    conn.execute(
        "UPDATE actions SET status = 'running', startedAt = ? WHERE actionId = ?",
        (utc_now_string(), action_id),
    )
    conn.commit()
    record_entry(conn, actor="adapters", event="actionStarted",
                 payload={"actionId": action_id, "tool": tool,
                          "profile": profile, "target": target})
    run_row = conn.execute("SELECT mode FROM runs WHERE runId = ?", (runId,)).fetchone()
    run_mode = run_row["mode"] if run_row else "LIVE"
    if sink:
        sink.emit({"type": "actionStarted", "step": step, "tool": tool,
                   "profile": profile, "mode": run_mode})

    coverage = None
    if _stopped(conn, runId):  # Stop was pressed while this step was being prepared
        result = {"status": "failed", "error": _STOPPED, "findings": []}
    else:
        live_target = target if run_mode == "LIVE" else ""
        judge = PROFILES.get(tool, {}).get(profile) == "passive"
        with TrafficCapture(live_target, runId, action_id, judge) as traffic, TargetWatch(live_target) as watched:
            result = adapter({
                "actionId": action_id, "runId": runId, "tool": tool, "target": target,
                "profile": profile, "parameters": parameters, "mode": run_mode,
            })
        coverage = " ".join(filter(None, [watched.note(), traffic.note])) or None
        result = traffic.add_to(result)
        if traffic.record:
            _save_raw(conn, runId, "capture", traffic.record["filePath"], traffic.record["sha256"])
        if _stopped(conn, runId):  # its scanner was ended, so this is not a full result
            result = {**result, "status": "failed", "error": _STOPPED}
    if result.get("status") == "done":
        gate.observe_tool_output(result.get("findings") or [])
        raw_file = result.get("rawFilePath")
        if raw_file:
            try:
                with open(raw_file, "r", encoding="utf-8", errors="replace") as stream:
                    gate.observe_tool_output(stream.read(2_000_000))
            except OSError:
                pass
    ended_at = utc_now_string()
    status = result.get("status", "failed")
    error = result.get("error")
    if status == "done":
        conn.execute(
            "UPDATE actions SET status = 'done', endedAt = ?, error = ? WHERE actionId = ?",
            (ended_at, coverage, action_id),
        )
        if result.get("rawFilePath") and result.get("sha256"):
            _save_raw(conn, runId, tool, result["rawFilePath"], result["sha256"])
        record_entry(conn, actor="adapters", event="actionFinished",
                     payload={"actionId": action_id, "status": status,
                              "rawSha256": result.get("sha256")})
        if sink:
            sink.emit({"type": "actionFinished", "step": step, "status": status,
                       "duration": None, "findingsCreated": 0})
    else:
        conn.execute(
            "UPDATE actions SET status = ?, endedAt = ?, error = ? WHERE actionId = ?",
            (status, ended_at, error, action_id),
        )
        record_entry(conn, actor="adapters", event="actionFailed",
                     payload={"actionId": action_id, "status": status,
                              "error": error})
        if sink:
            sink.emit({"type": "actionFailed", "step": step, "status": status,
                       "error": error})
    conn.commit()
    return {"actionId": action_id, "status": status,
            "error": error if status != "done" else None,
            "findings": result.get("findings") or [],
            "mode": result.get("mode")}


def _stopped(conn: sqlite3.Connection, run_id: str) -> bool:
    row = conn.execute("SELECT status, stopReason FROM runs WHERE runId = ?", (run_id,)).fetchone()
    return bool(row) and row["status"] == "stopped"


def _save_raw(conn: sqlite3.Connection, run_id: str, tool: str, path: str, sha256: str) -> None:
    conn.execute(
        "INSERT INTO rawOutputs (rawOutputId, runId, tool, filePath, sha256, capturedAt) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (make_id("W", _raw_count(conn) + 1), run_id, tool, path, sha256, utc_now_string()),
    )


def _raw_count(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT COUNT(*) AS n FROM rawOutputs").fetchone()["n"]


