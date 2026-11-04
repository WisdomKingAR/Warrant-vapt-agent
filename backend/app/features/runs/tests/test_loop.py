"""Run loop integration tests, docs/12 step C1.

A fake planner proposes one action, the gate ALLOWs it, a fake adapter
returns done, then the planner proposes stop. The loop must stop with
the planner stopReason.
"""

import json
import sqlite3
from typing import Any, Callable, Dict, List, Optional
from unittest.mock import MagicMock, patch

import pytest

from app.features.gateway.service import ActionGate, TaintMarker


def _gate(conn, scope_id="S-001"):
    taints = TaintMarker()
    return ActionGate(conn, scope_id=scope_id, taints=taints)
from app.features.approvals.service import ApprovalQueue
from app.features.runs.loop import MAX_ITERATIONS, build_run_state, run_loop
from app.features.runs.service import create_run
from app.shared.db import connect, create_tables


def _db():
    conn = connect(":memory:")
    create_tables(conn)
    return conn


def _seed_scope(conn, scope_id="S-001"):
    conn.execute(
        "INSERT INTO scopes (scopeId, targets, exclusions, assetImpact, allowedTools, rateLimits, createdAt) "
        "VALUES (?, ?, '[]', '{}', ?, '{}', '2026-01-01T00:00:00Z')",
        (scope_id, json.dumps(["192.168.1.1"]), json.dumps(["nmap"])),
    )
    conn.commit()


class _FakeSink:
    def __init__(self):
        self.events: List[dict] = []

    def emit(self, event: dict):
        self.events.append(event)


class _FakeAdapter:
    def __init__(self, findings=None):
        self._findings = findings or []

    def __call__(self, action: dict) -> dict:
        return {"status": "done", "findings": self._findings}


def _make_replay_proposals(proposals_list):
    """Return a side_effect list for get_next_proposal mock."""
    return proposals_list


def test_loop_stop_on_planner_stop():
    """Loop stops when planner returns decision=stop."""
    conn = _db()
    _seed_scope(conn)
    run = create_run(conn, scopeId="S-001", request="test", mode="REPLAY")
    run_id = run["runId"]

    from app.features.planner.schemas import Proposal

    stop_proposal = Proposal(
        decision="stop",
        rationale="Nothing to do.",
        stopReason="scanComplete",
    )

    gate = _gate(conn)
    approvals = ApprovalQueue(conn)
    sink = _FakeSink()

    with patch("app.features.runs.loop.get_next_proposal", return_value=stop_proposal):
        reason = run_loop(conn, run_id, "S-001", gate, approvals, {}, sink=sink)

    assert reason == "scanComplete"
    events = [e["event"] for e in sink.events]
    assert "runStopped" in events
    conn.close()


def test_loop_executes_one_action_then_stops():
    """Loop runs one adapter action then stops when planner says stop."""
    conn = _db()
    _seed_scope(conn)
    run = create_run(conn, scopeId="S-001", request="test", mode="REPLAY")
    run_id = run["runId"]

    from app.features.planner.schemas import Proposal

    run_proposal = Proposal(
        decision="runTool",
        tool="nmap",
        target="192.168.1.1",
        profile="nmapDiscovery",
        rationale="First scan.",
    )
    stop_proposal = Proposal(
        decision="stop",
        rationale="Done.",
        stopReason="goalMet",
    )

    proposals = iter([run_proposal, stop_proposal])
    gate = _gate(conn)
    approvals = ApprovalQueue(conn)
    adapter = _FakeAdapter()
    sink = _FakeSink()

    with patch("app.features.runs.loop.get_next_proposal", side_effect=proposals):
        reason = run_loop(conn, run_id, "S-001", gate, approvals,
                          {"nmap": adapter}, sink=sink)

    assert reason == "goalMet"
    conn.close()


def test_loop_stops_on_budget_exhausted():
    """Loop stops immediately when llmCallsLeft == 0."""
    conn = _db()
    _seed_scope(conn)
    run = create_run(conn, scopeId="S-001", request="test", mode="REPLAY")
    run_id = run["runId"]

    # Insert 40 fake llmCalls rows to exhaust budget.
    from app.shared.clock import utc_now_string
    for i in range(40):
        conn.execute(
            "INSERT INTO llmCalls (llmCallId, runId, role, model, cacheKey, label, "
            "promptTokens, completionTokens, timestamp) VALUES (?, ?, 'planner', "
            "'gemini', 'k', 'REPLAY', 0, 0, ?)",
            (f"L-{i:04d}", run_id, utc_now_string()),
        )
    conn.commit()

    gate = _gate(conn)
    approvals = ApprovalQueue(conn)
    sink = _FakeSink()

    reason = run_loop(conn, run_id, "S-001", gate, approvals, {}, sink=sink)

    assert reason == "budgetExhausted"
    conn.close()


def test_loop_error_threshold():
    """Loop stops after MAX_CONSECUTIVE_ERRORS planner failures."""
    conn = _db()
    _seed_scope(conn)
    run = create_run(conn, scopeId="S-001", request="test", mode="REPLAY")
    run_id = run["runId"]

    gate = _gate(conn)
    approvals = ApprovalQueue(conn)
    sink = _FakeSink()

    with patch("app.features.runs.loop.get_next_proposal",
               side_effect=RuntimeError("REPLAY cache miss")):
        reason = run_loop(conn, run_id, "S-001", gate, approvals, {}, sink=sink)

    assert reason == "errorThreshold"
    conn.close()
