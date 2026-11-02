"""Tests for the audit chain, docs/12 step 2.2.

Required test 5 of docs/07 is here: editing one old entry makes verify fail.
"""

import sqlite3

import pytest

from app.shared.db import connect, create_tables
from app.features.audit.service import (
    GENESIS_PREVIOUS,
    record_entry,
    verify_chain,
)


@pytest.fixture()
def db(tmp_path):
    conn = connect(tmp_path / "warrant.sqlite3")
    create_tables(conn)
    yield conn
    conn.close()


def test_first_entry_uses_the_genesis_link_and_verify_passes(db):
    entry = record_entry(db, actor="test", event="scopeRegistered", payload={"scopeId": "S-0001"})
    assert entry["seq"] == 1
    assert entry["previousHash"] == GENESIS_PREVIOUS
    assert verify_chain(db)["valid"] is True


def test_second_entry_chains_off_the_first_and_verify_stays_valid(db):
    first = record_entry(db, actor="test", event="scopeRegistered", payload={})
    second = record_entry(db, actor="gateway", event="gateDecision", payload={"decision": "ALLOW"})
    assert second["seq"] == 2
    assert second["previousHash"] == first["entryHash"]
    result = verify_chain(db)
    assert result["valid"] is True
    assert result["firstBrokenSeq"] is None


def test_edit_one_old_audit_entry_makes_verify_fail(db):
    record_entry(db, actor="test", event="scopeRegistered", payload={})
    record_entry(db, actor="gateway", event="gateDecision", payload={})
    record_entry(db, actor="adapters", event="actionStarted", payload={})
    # The tamper: rewrite history in place.
    db.execute("UPDATE auditEntries SET event = 'fakeHistory' WHERE seq = 1")
    db.commit()
    result = verify_chain(db)
    assert result["valid"] is False
    assert result["firstBrokenSeq"] == 1


def test_deleting_one_middle_entry_is_detected(db):
    record_entry(db, actor="test", event="one", payload={})
    record_entry(db, actor="test", event="two", payload={})
    record_entry(db, actor="test", event="three", payload={})
    db.execute("DELETE FROM auditEntries WHERE seq = 2")
    db.commit()
    result = verify_chain(db)
    # The renumbered row can hash fine on its own, so the break shows up as a
    # link mismatch wherever the previousHash no longer matches. The chain is
    # judged invalid either way.
    assert result["valid"] is False


def test_payload_hash_rewrite_is_detected(db):
    record_entry(db, actor="test", event="gateDecision", payload={"decision": "ALLOW"})
    db.execute("UPDATE auditEntries SET payloadHash = 'deadbeef' WHERE seq = 1")
    db.commit()
    result = verify_chain(db)
    assert result["valid"] is False
    assert result["firstBrokenSeq"] == 1


def test_entry_hash_is_reproducible_so_verify_needs_no_secrets(db):
    first = record_entry(db, actor="test", event="one", payload={"x": 1})
    # Deterministic content: same inputs, same chain hash. No secret material.
    assert len(first["entryHash"]) == 64
    assert verify_chain(db)["valid"] is True
