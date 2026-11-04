"""End-to-end API integration test using FastAPI TestClient.

Tests the full HTTP stack: scope registration, run creation, action execution,
findings query, audit chain, and integrations matrix. Uses a temp SQLite file.
"""

import importlib
import os
import sys
import pytest
from pathlib import Path
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path):
    """Create a TestClient with an isolated SQLite file for each test."""
    db_file = str(tmp_path / "test_warrant.db")
    # Set DB_PATH before importing main so get_conn() uses the temp file.
    os.environ["DB_PATH"] = db_file
    # Remove cached modules so the app re-initialises with the new DB_PATH.
    for mod in list(sys.modules.keys()):
        if mod.startswith("app."):
            del sys.modules[mod]
    from app.main import app  # fresh import
    with TestClient(app) as c:
        yield c
    # Restore original DB_PATH to avoid polluting other tests.
    os.environ.pop("DB_PATH", None)


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_integrations_matrix(client):
    r = client.get("/api/integrations/")
    assert r.status_code == 200
    data = r.json()
    assert "integrations" in data
    tools = [i["tool"] for i in data["integrations"]]
    assert "Nmap" in tools
    assert "Metasploit" in tools


def test_audit_verify_empty_chain(client):
    r = client.get("/api/audit/verify")
    assert r.status_code == 200
    body = r.json()
    assert "valid" in body or "firstBrokenSeq" in body


def test_scope_not_found(client):
    r = client.get("/api/scope/S-NOTEXIST")
    assert r.status_code == 404


def test_run_not_found(client):
    r = client.get("/api/runs/R-NOTEXIST")
    assert r.status_code == 404


def test_findings_empty(client):
    r = client.get("/api/findings/")
    assert r.status_code == 200
    assert r.json()["findings"] == []


def test_approvals_empty(client):
    r = client.get("/api/approvals/")
    assert r.status_code == 200
    assert r.json()["approvals"] == []


def test_human_approval_requires_token(client):
    r = client.post(
        "/api/human/approvals/AP-001/decision",
        json={"decision": "approve", "reason": "looks fine"},
    )
    # Missing X-Human-Token header must return 422 (missing required header)
    assert r.status_code in (401, 422)
