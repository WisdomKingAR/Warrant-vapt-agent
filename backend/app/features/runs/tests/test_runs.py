"""Tests for the run skeleton, docs/12 step 3.1.

Success criterion: a fake adapter can run and report status. The gate
enforcement rules from step 2.x are exercised through the same path.
"""

import pytest

from app.shared.db import connect, create_tables
from app.features.scope import service as scope_service
from app.features.gateway.service import ActionGate, TaintMarker
from app.features.approvals.service import ApprovalQueue
from app.features.runs import service as runs


RESOLVER_IN = lambda host: ["192.0.2.77"]  # noqa: E731


@pytest.fixture()
def conn(tmp_path):
    db = connect(tmp_path / "warrant.sqlite3")
    create_tables(db)
    scope_service.register_scope(
        db,
        targets=["192.0.2.0/24"],
        exclusions=[],
        assetImpact={},
        allowedTools=["nmap", "zap", "nikto"],
        rateLimits={},
        actor="test",
    )
    yield db
    db.close()


@pytest.fixture()
def queue(conn):
    q = ApprovalQueue(conn)
    q.issue_token()
    return q


class Sink(runs.EventSink):
    def __init__(self):
        self.events = []

    def emit(self, event: dict):
        self.events.append(event)


def fake_adapter(conn, calls):
    """A deterministic fake adapter. It proves the contract, not a tool."""
    def run(action):
        calls.append(action)
        calls[-1]["started"] = True
        return {
            "status": "done",
            "rawFilePath": "fixtures/fake.xml",
            "sha256": "a" * 64,
            "exitCode": 0,
            "findings": [],
            "error": None,
        }
    return run


def execute(conn, queue, adapters, *, tool="nmap", profile="nmapDiscovery", sink=None, gate=None, target="192.0.2.77"):
    sink = sink or Sink()
    gate = gate or ActionGate(conn, scope_id="S-0001", taints=TaintMarker())
    return runs.execute_action(
        conn, runId="R-0001",
        action={"tool": tool, "target": target, "profile": profile, "parameters": {}},
        gate=gate, adapters=adapters, approvals=queue, sink=sink,
        resolver=RESOLVER_IN,
    )


def test_fake_adapter_runs_and_reports_done_status(conn, queue):
    calls = []
    outcome = execute(conn, queue, {"nmap": fake_adapter(conn, calls)})
    assert outcome["status"] == "done"
    assert len(calls) == 1
    assert calls[0]["tool"] == "nmap"
    actions = conn.execute("SELECT status FROM actions WHERE runId = 'R-0001'").fetchall()
    assert actions[0]["status"] == "done"
    raw = conn.execute("SELECT sha256, filePath FROM rawOutputs").fetchone()
    assert raw["sha256"] == "a" * 64
    assert raw["filePath"] == "fixtures/fake.xml"


def test_event_sequence_for_a_done_adapter(conn, queue):
    sink = Sink()
    execute(conn, queue, {"nmap": fake_adapter(conn, [])}, tool="nmap",
            profile="nmapDiscovery", sink=sink)
    names = [e["event"] for e in sink.events]
    assert names == ["actionStarted", "actionFinished"]


def test_action_started_event_carries_step_fields(conn, queue):
    sink = Sink()
    execute(conn, queue, {"nmap": fake_adapter(conn, [])}, tool="nmap",
            profile="nmapDiscovery", sink=sink)
    started = sink.events[0]
    assert started["tool"] == "nmap"
    assert started["profile"] == "nmapDiscovery"
    assert started["step"] == 1


def test_held_action_never_invokes_the_adapter(conn, queue):
    calls = []
    outcome = execute(conn, queue, {"zap": fake_adapter(conn, calls)},
                      tool="zap", profile="zapActiveScan")
    assert outcome["status"] == "held"
    assert calls == []
    actions = conn.execute("SELECT status FROM actions").fetchall()
    assert actions[0]["status"] == "held"
    assert len(queue.pending()) == 1


def test_denied_action_never_invokes_the_adapter(conn, queue):
    calls = []
    outcome = execute(
        conn, queue, {"nmap": fake_adapter(conn, calls)},
        tool="nmap", profile="nmapDiscovery", target="203.0.113.5",
    )
    assert outcome["status"] == "denied"
    assert calls == []
    actions = conn.execute("SELECT error, status FROM actions").fetchall()
    assert actions[0]["status"] == "denied"
    assert "scope" in actions[0]["error"].lower()


def test_failed_adapter_records_the_error_and_keeps_going(conn, queue):
    def failing(action):
        return {"status": "failed", "rawFilePath": None, "sha256": None,
                "exitCode": 2, "findings": [], "error": "exit code 2, tool failed"}

    outcome = execute(conn, queue, {"nmap": failing}, tool="nmap", profile="nmapDiscovery")
    assert outcome["status"] == "failed"
    actions = conn.execute("SELECT error, status FROM actions").fetchall()
    assert actions[0]["status"] == "failed"
    assert actions[0]["error"] == "exit code 2, tool failed"
    # No raw output row when nothing was produced.
    assert conn.execute("SELECT COUNT(*) AS n FROM rawOutputs").fetchone()["n"] == 0


def test_unknown_tool_never_runs(conn, queue):
    calls = []
    outcome = execute(conn, queue, {}, tool="metasploit", profile="exploit")
    assert outcome["status"] == "denied"
    assert calls == []  # there is no adapter and none is invented


def test_stop_run_records_a_stop_reason(conn):
    runs.create_run(conn, scopeId="S-0001", request="scan the lab", mode="LIVE")
    runs.stop_run(conn, "R-0001", reason="analystStop")
    row = conn.execute("SELECT stopReason, status, endedAt FROM runs WHERE runId = 'R-0001'").fetchone()
    assert row["stopReason"] == "analystStop"
    assert row["status"] == "stopped"
    assert row["endedAt"] is not None
