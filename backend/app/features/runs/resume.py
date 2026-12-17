"""Continue a run that paused for human approval.

Only the human route can decide. This module reads that decision and, for an
approved action whose hash still matches, runs exactly that action once.
"""

import json
import sqlite3
from typing import Callable, Dict, Optional

from app.features.approvals.service import ApprovalQueue
from app.features.audit.api import record_entry
from app.features.gateway.service import ActionGate, action_hash
from app.features.runs.ingest import store_adapter_findings
from app.features.runs.loop import run_loop
from app.features.runs.service import EventSink, run_adapter


class ResumeError(Exception):
    """There is nothing that may be resumed right now."""


def _restore_taints(conn: sqlite3.Connection, run_id: str, gate: ActionGate) -> None:
    """A resumed run must remember what earlier tool output named."""
    rows = conn.execute(
        "SELECT * FROM findings WHERE runId = ?", (run_id,)
    ).fetchall()
    gate.observe_tool_output([dict(row) for row in rows])
    for row in conn.execute("SELECT filePath FROM rawOutputs WHERE runId = ?", (run_id,)):
        try:
            with open(row["filePath"], "r", encoding="utf-8", errors="replace") as stream:
                gate.observe_tool_output(stream.read(2_000_000))
        except OSError:
            pass


def _set_action(conn: sqlite3.Connection, action_id: str, status: str, error: str) -> None:
    conn.execute("UPDATE actions SET status = ?, error = ? WHERE actionId = ?",
                 (status, error, action_id))
    conn.commit()


def resume_run(conn: sqlite3.Connection, run_id: str, scope_id: str, gate: ActionGate,
               approvals: ApprovalQueue, adapters: Dict[str, Callable],
               sink: Optional[EventSink] = None) -> str:
    action = conn.execute(
        "SELECT a.*, p.approvalId, p.decision FROM actions a "
        "JOIN approvals p ON p.actionId = a.actionId "
        "WHERE a.runId = ? AND a.status = 'held'", (run_id,)
    ).fetchone()
    if action is None:
        raise ResumeError("No action is waiting in this run.")
    if action["decision"] is None:
        raise ResumeError("The held action has not been approved or rejected yet.")

    # Claim the action and the run first, so a second call cannot run it again.
    claimed = conn.execute(
        "UPDATE actions SET status = 'running' WHERE actionId = ? AND status = 'held'",
        (action["actionId"],),
    )
    resumed = conn.execute(
        "UPDATE runs SET status = 'running' WHERE runId = ? AND status = 'held'", (run_id,)
    )
    if claimed.rowcount != 1 or resumed.rowcount != 1:
        conn.rollback()
        raise ResumeError("This run is not waiting for approval.")
    conn.commit()

    try:
        _finish_held(conn, run_id, scope_id, action, gate, approvals, adapters, sink)
    except Exception as exc:
        _set_action(conn, action["actionId"], "failed", f"{type(exc).__name__}: {str(exc)[:300]}")
        raise

    return run_loop(conn, run_id, scope_id, gate, approvals, adapters, sink=sink)


def _finish_held(conn: sqlite3.Connection, run_id: str, scope_id: str, action: sqlite3.Row,
                 gate: ActionGate, approvals: ApprovalQueue,
                 adapters: Dict[str, Callable], sink: Optional[EventSink]) -> None:
    """Run the claimed action if the human approved it, otherwise close it."""
    _restore_taints(conn, run_id, gate)
    parameters = json.loads(action["parameters"] or "{}")
    current_hash = action_hash(action["tool"], action["target"], action["profile"], parameters)
    grant = approvals.authorization_for(action["approvalId"], current_hash)

    if grant is None:
        _set_action(conn, action["actionId"], "rejected", "not approved by the human")
    else:
        # The scope may have changed since the hold. A DENY still wins.
        verdict = gate.decide(action["tool"], action["target"], action["profile"], parameters)
        if verdict["decision"] == "DENY":
            _set_action(conn, action["actionId"], "denied", verdict["reason"])
        else:
            record_entry(conn, actor="loop", event="approvedActionStarted",
                         payload={"actionId": action["actionId"],
                                  "approvalId": action["approvalId"]})
            result = run_adapter(
                conn, action_id=action["actionId"], runId=run_id, tool=action["tool"],
                target=action["target"], profile=action["profile"],
                parameters=parameters, gate=gate, adapters=adapters, sink=sink,
            )
            if result["status"] == "done":
                store_adapter_findings(conn, run_id, scope_id,
                                       result.get("findings") or [], sink)
