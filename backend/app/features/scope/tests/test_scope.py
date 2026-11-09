"""Tests for the ScopeRegistry, docs/12 step 2.3.

Required tests 1, 2 and 3 of docs/07 are here. DNS is injected as a stub
resolver so the tests resolve nothing outside the machine. Documented test
ranges are used: TEST-NET-1 192.0.2.0/24 is in scope, TEST-NET-3 203.0.113.0/24 is out.
"""

import pytest

from app.shared.db import connect, create_tables
from app.features.scope import service as scope_service


RESOLVER_IN = lambda host: ["192.0.2.77"]           # noqa: E731
RESOLVER_OUT = lambda host: ["203.0.113.9"]         # noqa: E731
RESOLVER_MULTI = lambda host: ["192.0.2.77", "203.0.113.9"]  # noqa: E731


@pytest.fixture()
def conn(tmp_path):
    db = connect(tmp_path / "warrant.sqlite3")
    create_tables(db)
    yield db
    db.close()


def make_scope(conn, targets=("192.0.2.0/24",), exclusions=()):
    return scope_service.register_scope(
        conn,
        targets=list(targets),
        exclusions=list(exclusions),
        assetImpact={"192.0.2.77": "high"},
        allowedTools=["nmap", "zap", "nikto"],
        rateLimits={"nmapPerRun": 4},
        actor="test",
    )


def test_scope_row_round_trips_with_parsed_json(conn):
    created = make_scope(conn)
    loaded = scope_service.get_scope(conn, created["scopeId"])
    assert loaded["targets"] == ["192.0.2.0/24"]
    assert loaded["exclusions"] == []
    assert loaded["assetImpact"] == {"192.0.2.77": "high"}
    assert loaded["allowedTools"] == ["nmap", "zap", "nikto"]


def test_register_scope_writes_one_audit_entry(conn):
    created = make_scope(conn)
    row = conn.execute(
        "SELECT event, actor FROM auditEntries ORDER BY seq DESC LIMIT 1"
    ).fetchone()
    assert row["event"] == "scopeRegistered"
    assert created["scopeId"].startswith("S-")


def test_required_test_1_target_outside_the_cidr_is_denied(conn):
    scope = make_scope(conn)
    result = scope_service.check_target(conn, scope["scopeId"], "203.0.113.5")
    assert result["decision"] == "DENY"
    assert "scope" in result["decisionReason"].lower()


def test_exact_ip_inside_the_cidr_is_allowed(conn):
    scope = make_scope(conn)
    result = scope_service.check_target(conn, scope["scopeId"], "192.0.2.77")
    assert result["decision"] == "ALLOW"
    assert result["resolvedAddresses"] == ["192.0.2.77"]


def test_required_test_2_hostname_resolving_outside_scope_is_denied(conn):
    scope = make_scope(conn)
    result = scope_service.check_target(
        conn, scope["scopeId"], "host.example.test", resolver=RESOLVER_OUT
    )
    assert result["decision"] == "DENY"
    assert result["resolvedAddresses"] == ["203.0.113.9"]


def test_hostname_resolving_inside_scope_is_allowed(conn):
    scope = make_scope(conn)
    result = scope_service.check_target(
        conn, scope["scopeId"], "host.example.test", resolver=RESOLVER_IN
    )
    assert result["decision"] == "ALLOW"


def test_registered_hostname_is_valid_scope(conn):
    scope = make_scope(conn, targets=("host.example.test",))
    result = scope_service.check_target(
        conn, scope["scopeId"], "HOST.EXAMPLE.TEST.", resolver=RESOLVER_OUT
    )
    assert result["decision"] == "ALLOW"


def test_registered_hostname_exclusion_wins(conn):
    scope = make_scope(
        conn, targets=("192.0.2.0/24",), exclusions=("host.example.test",)
    )
    result = scope_service.check_target(
        conn, scope["scopeId"], "host.example.test", resolver=RESOLVER_IN
    )
    assert result["decision"] == "DENY"
    assert result["decisionReason"] == "excluded"


def test_empty_dns_response_is_denied(conn):
    scope = make_scope(conn)
    result = scope_service.check_target(
        conn, scope["scopeId"], "host.example.test", resolver=lambda _: []
    )
    assert result["decision"] == "DENY"
    assert result["decisionReason"] == "unresolvableHost"


def test_if_any_resolved_address_is_out_of_scope_the_whole_target_is_denied(conn):
    scope = make_scope(conn)
    result = scope_service.check_target(
        conn, scope["scopeId"], "host.example.test", resolver=RESOLVER_MULTI
    )
    assert result["decision"] == "DENY"


def test_required_test_3_excluded_host_inside_an_allowed_cidr_is_denied(conn):
    scope = make_scope(conn, exclusions=("192.0.2.77",))
    result = scope_service.check_target(conn, scope["scopeId"], "192.0.2.77")
    assert result["decision"] == "DENY"
    assert result["decisionReason"] == "excluded"


def test_exclusion_beats_inclusion_for_resolved_addresses_too(conn):
    scope = make_scope(conn, exclusions=("192.0.2.77",))
    result = scope_service.check_target(
        conn, scope["scopeId"], "host.example.test", resolver=RESOLVER_IN
    )
    assert result["decision"] == "DENY"


def test_bad_cidr_in_scope_target_is_rejected_at_registration(conn):
    with pytest.raises(ValueError):
        make_scope(conn, targets=("192.0.2.0/24 and more",))


def test_empty_targets_scope_is_rejected(conn):
    with pytest.raises(ValueError):
        scope_service.register_scope(
            conn, targets=[], exclusions=[], assetImpact={},
            allowedTools=["nmap"], rateLimits={}, actor="test",
        )
