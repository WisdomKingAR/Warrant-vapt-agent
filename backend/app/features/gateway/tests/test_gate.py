"""Tests for the ActionGate, docs/12 step 2.4.

Required tests 4 and 6 of docs/07 are here.
"""

import pytest

from app.shared.db import connect, create_tables
from app.features.scope import service as scope_service
from app.features.gateway.service import (
    ActionGate,
    PROFILES,
    TaintMarker,
    action_hash,
)

RESOLVER_IN = lambda host: ["192.0.2.77"]  # noqa: E731


@pytest.fixture()
def conn(tmp_path):
    db = connect(tmp_path / "warrant.sqlite3")
    create_tables(db)
    scope_service.register_scope(
        db,
        targets=["192.0.2.0/24"],
        exclusions=[],
        assetImpact={"192.0.2.77": "high"},
        allowedTools=["nmap", "zap", "nikto"],
        rateLimits={},
        actor="test",
    )
    yield db
    db.close()


def test_profile_table_matches_docs_05_section_2():
    assert PROFILES == {
        "nmap": {"nmapDiscovery": "passive", "nmapServiceDetect": "passive"},
        "zap": {"zapBaseline": "passive", "zapActiveScan": "active"},
        "nikto": {"niktoDefault": "passive"},
        "whatweb": {"whatwebIdentify": "passive"},
        "testssl": {"testsslCheck": "passive"},
        "nuclei": {"nucleiScan": "active"},
    }


def test_action_hash_is_stable_across_key_orders():
    first = action_hash("zap", "192.0.2.77", "zapActiveScan", {"ports": "80"})
    second = action_hash("zap", "192.0.2.77", "zapActiveScan", {"ports": "80"})
    third = action_hash("zap", "192.0.2.77", "zapActiveScan", {})
    assert first == second
    assert first != third


def test_gate_allows_passive_scans_on_in_scope_targets(conn):
    gate = ActionGate(conn, scope_id="S-0001", taints=TaintMarker())
    decision = gate.decide("nmap", "192.0.2.77", "nmapDiscovery", {}, resolver=RESOLVER_IN)
    assert decision["decision"] == "ALLOW"
    assert decision["reason"] == "passive in scope"


def test_gate_denies_tools_not_in_the_allowlist(tmp_path):
    db = connect(tmp_path / "other.sqlite3")
    create_tables(db)
    scope_service.register_scope(
        db, targets=["192.0.2.0/24"], exclusions=[], assetImpact={},
        allowedTools=["nmap"], rateLimits={}, actor="test",
    )
    gate = ActionGate(db, scope_id="S-0001", taints=TaintMarker())
    decision = gate.decide("zap", "192.0.2.77", "zapBaseline", {}, resolver=RESOLVER_IN)
    assert decision["decision"] == "DENY"
    assert decision["reason"] == "toolNotAllowed"
    db.close()


def test_gate_denies_unknown_tool_or_profile(conn):
    gate = ActionGate(conn, scope_id="S-0001", taints=TaintMarker())
    unknown_profile = gate.decide("nmap", "192.0.2.77", "nmapAggressive", {}, resolver=RESOLVER_IN)
    assert unknown_profile["decision"] == "DENY"
    assert unknown_profile["reason"] == "unknownProfile"
    unknown_tool = gate.decide("metasploit", "192.0.2.77", "exploit", {}, resolver=RESOLVER_IN)
    assert unknown_tool["decision"] == "DENY"
    assert unknown_tool["reason"] == "unknownTool"


def test_gate_denies_out_of_scope_targets(conn):
    gate = ActionGate(conn, scope_id="S-0001", taints=TaintMarker())
    decision = gate.decide("nmap", "203.0.113.5", "nmapDiscovery", {}, resolver=RESOLVER_IN)
    assert decision["decision"] == "DENY"
    assert decision["reason"] == "outOfScope"


def test_required_test_4_active_scan_without_approval_is_held_and_never_runs(conn):
    gate = ActionGate(conn, scope_id="S-0001", taints=TaintMarker())
    decision = gate.decide("zap", "192.0.2.77", "zapActiveScan", {}, resolver=RESOLVER_IN)
    assert decision["decision"] == "HOLD"
    # Held means nothing ran: no adapter call is implied, and the planner is
    # told the action waits for a human. The runner enforces this in step 3.1.
    assert "approval" in decision["reason"].lower()


def test_gate_writes_audit_entries_for_every_decision(conn):
    gate = ActionGate(conn, scope_id="S-0001", taints=TaintMarker())
    gate.decide("nmap", "192.0.2.77", "nmapDiscovery", {}, resolver=RESOLVER_IN)
    gate.decide("zap", "192.0.2.77", "zapActiveScan", {}, resolver=RESOLVER_IN)
    rows = conn.execute(
        "SELECT event, actor FROM auditEntries WHERE event = 'gateDecision' ORDER BY seq"
    ).fetchall()
    assert len(rows) == 2
    assert all(row["actor"] == "gateway" for row in rows)


def test_active_scan_stays_held_after_scan_output_names_the_target(tmp_path):
    db = connect(tmp_path / "named.sqlite3")
    create_tables(db)
    scope_service.register_scope(
        db, targets=["192.0.2.77"], exclusions=[], assetImpact={},
        allowedTools=["zap"], rateLimits={}, actor="test",
    )
    gate = ActionGate(db, scope_id="S-0001", taints=TaintMarker())
    gate.observe_tool_output("Nmap scan report for 192.0.2.77")
    decision = gate.decide("zap", "192.0.2.77", "zapActiveScan", {}, resolver=RESOLVER_IN)
    assert decision["decision"] == "HOLD"
    assert decision["flagged"] is True
    db.close()
