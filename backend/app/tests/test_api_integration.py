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
    assert r.headers.get("x-request-id")


def test_unhandled_error_is_sanitized_and_correlated(client):
    @client.app.get("/__test/unhandled", include_in_schema=False)
    async def fail_request():
        raise RuntimeError("secret-token-value")

    r = client.get("/__test/unhandled")
    assert r.status_code == 500
    body = r.json()["error"]
    assert body["code"] == "internal"
    assert body["requestId"] == r.headers["x-request-id"]
    assert "secret-token-value" not in r.text


def test_invalid_scope_and_patch_values_are_not_internal_errors(client):
    # Hostnames are valid scope entries, so use a malformed CIDR here.
    invalid_scope = client.post("/api/scope/", json={"targets": ["192.0.2.0/33"]})
    assert invalid_scope.status_code == 422
    assert invalid_scope.json()["error"]["code"] == "invalidScope"

    out_of_scope = client.post(
        "/api/scope/",
        json={"targets": ["192.0.2.0/24"], "allowedTools": ["nmap"]},
    )
    scope_id = out_of_scope.json()["scopeId"]
    denied = client.post(
        "/api/scope/check", json={"scopeId": scope_id, "target": "198.51.100.1"}
    )
    assert denied.status_code == 200
    assert denied.json()["decision"] == "DENY"

    patch = client.patch(
        "/api/findings/F-NOTEXIST",
        json={"field": "status", "value": "not-a-status", "reason": "test"},
    )
    assert patch.status_code == 422
    assert patch.json()["error"]["code"] == "invalidRequest"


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


def test_create_and_read_scope(client):
    """Regression test: POST /api/scope/ must return 201, not 500.

    Covers the full HTTP path: register a scope, then read it back.
    Prevents the missing-actor bug in features/scope/router.py from recurring.
    """
    r = client.post(
        "/api/scope/",
        json={
            "targets": ["192.0.2.0/24"],
            "exclusions": [],
            "assetImpact": {"192.0.2.77": "high"},
            "allowedTools": ["nmap", "zap", "nikto"],
            "rateLimits": {},
        },
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert "scopeId" in body
    assert body["targets"] == ["192.0.2.0/24"]
    scope_id = body["scopeId"]

    r2 = client.get(f"/api/scope/{scope_id}")
    assert r2.status_code == 200, r2.text
    assert r2.json()["scopeId"] == scope_id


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
