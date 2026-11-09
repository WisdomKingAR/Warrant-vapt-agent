"""Tests for the shared SQLite schema and connection, docs/12 step 2.1.

The table list is the state table in docs/02 section 5.
"""

import sqlite3

from app.shared.db import TABLE_NAMES, connect, create_tables

EXPECTED_TABLES = {
    "scopes", "runs", "actions", "rawOutputs",
    "findings", "evidence", "approvals", "auditEntries", "llmCalls",
    "debateResults", "nvdCache",
}


def test_table_names_match_the_architecture_state_list():
    assert set(TABLE_NAMES) == EXPECTED_TABLES
    assert len(TABLE_NAMES) == 11


def test_create_tables_makes_all_nine_tables(tmp_path):
    conn = connect(tmp_path / "warrant.sqlite3")
    try:
        create_tables(conn)
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
        names = {row["name"] for row in rows}
        assert names == EXPECTED_TABLES
    finally:
        conn.close()


def test_connect_enforces_foreign_keys(tmp_path):
    conn = connect(tmp_path / "warrant.sqlite3")
    try:
        pragma = conn.execute("PRAGMA foreign_keys").fetchone()
        assert pragma[0] == 1
    finally:
        conn.close()


def test_create_tables_is_idempotent_and_runs_still_work(tmp_path):
    db_file = tmp_path / "warrant.sqlite3"
    conn = connect(db_file)
    try:
        create_tables(conn)
        create_tables(conn)
        # A representative shape check: a run row round trips.
        conn.execute(
            "INSERT INTO runs (runId, scopeId, request, mode, status, startedAt) "
            "VALUES ('R-0001', 'S-0001', 'scan the host', 'LIVE', 'running', '2026-11-02T10:00:00Z')"
        )
        row = conn.execute("SELECT request, mode FROM runs WHERE runId = 'R-0001'").fetchone()
        assert row["request"] == "scan the host"
        assert row["mode"] == "LIVE"
    finally:
        conn.close()
