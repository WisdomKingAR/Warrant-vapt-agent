import pytest
from fastapi import HTTPException

from app.features.debate.router import run_debate
from app.features.findings.service import store_finding
from app.shared.clock import utc_now_string
from app.shared.db import connect, create_tables


def test_debate_route_returns_expected_conflict_below_threshold(tmp_path, monkeypatch):
    db_path = tmp_path / "debate.sqlite3"
    conn = connect(db_path)
    create_tables(conn)
    now = utc_now_string()
    conn.execute(
        "INSERT INTO scopes (scopeId, targets, exclusions, assetImpact, allowedTools, rateLimits, createdAt) "
        "VALUES ('S-1', '[\"192.0.2.1\"]', '[]', '{}', '[\"nmap\"]', '{}', ?)", (now,)
    )
    conn.execute(
        "INSERT INTO runs (runId, scopeId, request, mode, status, startedAt) "
        "VALUES ('R-1', 'S-1', 'test', 'REPLAY', 'stopped', ?)", (now,)
    )
    finding = store_finding(conn, {
        "runId": "R-1", "title": "Low priority observation",
        "asset": {"host": "192.0.2.1", "port": 80, "protocol": "http"},
        "sources": [{"tool": "nmap", "ruleId": "http", "mode": "REPLAY", "toolSeverity": "medium"}],
        "evidence": [{"tool": "nmap", "runId": "R-1", "rawRef": "fixture.txt", "excerpt": "http",
                      "capturedAt": now, "sha256": "0" * 64}],
        "severity": "medium", "observation": "HTTP service present",
    })
    conn.close()
    monkeypatch.setenv("DB_PATH", str(db_path))

    with pytest.raises(HTTPException) as exc:
        run_debate(finding["findingId"]).send(None)

    assert exc.value.status_code == 409
    assert exc.value.detail["error"] == "severityBelowThreshold"
