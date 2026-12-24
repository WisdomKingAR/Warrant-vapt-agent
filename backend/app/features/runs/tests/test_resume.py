"""Approval resume. A held action runs only after the human approves it, once."""

from unittest.mock import patch

import pytest

from app.features.approvals.service import ApprovalQueue
from app.features.gateway.service import ActionGate, TaintMarker
from app.features.planner.schemas import Proposal
from app.features.runs.loop import run_loop
from app.features.runs.adapters import ADAPTERS
from app.features.runs.resume import ResumeError, resume_run
from app.features.runs.service import create_run, stop_run
from app.features.runs.tests.test_loop import _db, _seed_scope

ACTIVE = Proposal(decision="runTool", tool="zap", target="192.168.1.1",
                  profile="zapActiveScan", rationale="Active checks.")
STOP = Proposal(decision="stop", rationale="Done.", stopReason="scanComplete")
PLANNER = "app.features.runs.loop.get_next_proposal"


class _Adapter:
    def __init__(self):
        self.calls = 0

    def __call__(self, action):
        self.calls += 1
        return {"status": "done", "findings": []}


def _held_run():
    conn = _db()
    _seed_scope(conn)
    conn.execute("UPDATE scopes SET allowedTools = '[\"zap\"]'")
    run_id = create_run(conn, scopeId="S-001", request="t", mode="REPLAY")["runId"]
    queue = ApprovalQueue(conn)
    queue.issue_token()
    adapter = _Adapter()
    with patch(PLANNER, return_value=ACTIVE):
        reason = run_loop(conn, run_id, "S-001", _gate(conn), queue, {"zap": adapter})
    assert reason == "awaitingApproval"
    return conn, run_id, queue, adapter


def _gate(conn):
    return ActionGate(conn, scope_id="S-001", taints=TaintMarker())


def _decide(queue, decision):
    pending = queue.pending()[0]
    queue.decide(pending["approvalId"], token=queue.token(), decision=decision, reason="ok")


def _resume(conn, run_id, queue, adapter):
    with patch(PLANNER, return_value=STOP):
        return resume_run(conn, run_id, "S-001", _gate(conn), queue, {"zap": adapter})


def _value(conn, sql):
    return conn.execute(sql).fetchone()[0]


def test_held_action_pauses_the_run_without_running():
    conn, _, _, adapter = _held_run()
    assert adapter.calls == 0
    assert _value(conn, "SELECT status FROM runs") == "held"


def test_resume_before_a_decision_is_refused():
    conn, run_id, queue, adapter = _held_run()
    with pytest.raises(ResumeError):
        _resume(conn, run_id, queue, adapter)
    assert adapter.calls == 0


def test_approved_action_runs_once_and_the_run_finishes():
    conn, run_id, queue, adapter = _held_run()
    _decide(queue, "approve")
    assert _resume(conn, run_id, queue, adapter) == "scanComplete"
    with pytest.raises(ResumeError):
        _resume(conn, run_id, queue, adapter)
    assert adapter.calls == 1
    assert _value(conn, "SELECT status FROM actions") == "done"


def test_rejected_action_never_runs():
    conn, run_id, queue, adapter = _held_run()
    _decide(queue, "reject")
    assert _resume(conn, run_id, queue, adapter) == "scanComplete"
    assert adapter.calls == 0
    assert _value(conn, "SELECT status FROM actions") == "rejected"


def test_changed_action_does_not_inherit_the_approval():
    conn, run_id, queue, adapter = _held_run()
    _decide(queue, "approve")
    conn.execute("UPDATE actions SET target = '192.168.1.9'")
    _resume(conn, run_id, queue, adapter)
    assert adapter.calls == 0


def test_scope_change_after_approval_still_denies():
    conn, run_id, queue, adapter = _held_run()
    _decide(queue, "approve")
    conn.execute("UPDATE scopes SET exclusions = '[\"192.168.1.1\"]'")
    _resume(conn, run_id, queue, adapter)
    assert adapter.calls == 0
    assert _value(conn, "SELECT status FROM actions") == "denied"


def test_a_run_stopped_mid_loop_stays_stopped():
    conn = _db()
    _seed_scope(conn)
    conn.execute("UPDATE scopes SET allowedTools = '[\"zap\"]'")
    run_id = create_run(conn, scopeId="S-001", request="t", mode="REPLAY")["runId"]
    queue = ApprovalQueue(conn)
    queue.issue_token()

    def stop_while_planning(*_args, **_kwargs):
        stop_run(conn, run_id, reason="analystStopped")
        return ACTIVE

    with patch(PLANNER, side_effect=stop_while_planning):
        run_loop(conn, run_id, "S-001", _gate(conn), queue, {})
    assert _value(conn, "SELECT status FROM runs") == "stopped"
    assert queue.pending() == []


def test_stopping_a_held_run_drops_its_pending_approval():
    conn, run_id, queue, _ = _held_run()
    stop_run(conn, run_id, reason="analystStopped")
    assert queue.pending() == []


def test_a_crash_during_resume_does_not_leave_the_action_running():
    conn, run_id, queue, _ = _held_run()
    _decide(queue, "approve")

    def broken(_action):
        raise RuntimeError("scanner unreachable")

    with pytest.raises(RuntimeError):
        _resume(conn, run_id, queue, broken)
    assert _value(conn, "SELECT status FROM actions") == "failed"


def test_the_whole_demo_holds_then_finishes_after_approval():
    conn = _db()
    _seed_scope(conn, targets=["http://192.168.1.1:8080"])
    conn.execute("UPDATE scopes SET allowedTools = '[\"nmap\", \"zap\"]'")
    run_id = create_run(conn, scopeId="S-001", request="t", mode="REPLAY")["runId"]
    queue = ApprovalQueue(conn)
    queue.issue_token()

    assert run_loop(conn, run_id, "S-001", _gate(conn), queue, ADAPTERS) == "awaitingApproval"
    _decide(queue, "approve")
    assert resume_run(conn, run_id, "S-001", _gate(conn), queue, ADAPTERS) == "scanComplete"

    rows = conn.execute("SELECT profile, status FROM actions ORDER BY actionId").fetchall()
    assert [tuple(r) for r in rows] == [
        ("nmapServiceDetect", "done"), ("zapBaseline", "done"), ("zapActiveScan", "done"),
    ]
