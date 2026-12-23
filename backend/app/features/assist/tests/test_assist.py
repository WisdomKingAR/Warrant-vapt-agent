"""The model writes. It never decides, and its failure breaks nothing."""

import json

import pytest

from app.features.assist import service
from app.features.findings.api import get_finding, store_finding
from app.features.reports import service as reports
from app.features.runs.service import create_run
from app.features.scope.api import register_scope
from app.shared.db import connect, create_tables


class _Record:
    model = "gemini:test"
    label = "LIVE"


def _answers(payload, seen=None):
    def fake(**kwargs):
        if seen is not None:
            seen.append(kwargs)
        return payload, _Record()
    return fake


def _down(**_kwargs):
    raise RuntimeError("Live model provider timed out")


@pytest.fixture
def db():
    conn = connect(":memory:")
    create_tables(conn)
    scope = register_scope(conn, targets=["192.168.1.1"], exclusions=[], assetImpact={},
                           allowedTools=["zap"], rateLimits={}, actor="test")
    run = create_run(conn, scopeId=scope["scopeId"], request="t", mode="LIVE")
    finding = store_finding(conn, {
        "runId": run["runId"], "title": "CSP header not set", "severity": "medium",
        "observation": "no CSP header", "asset": {"host": "192.168.1.1", "port": 80},
        "sources": [{"tool": "zap", "ruleId": "10038", "mode": "LIVE", "toolSeverity": "medium"}],
        "evidence": [{"tool": "zap", "runId": run["runId"], "rawRef": "x", "excerpt": "no CSP",
                      "capturedAt": "2026-01-01T00:00:00Z", "sha256": "0" * 64}],
    })
    yield conn, run["runId"], finding["findingId"]
    conn.close()


def _report_html(conn, run_id, tmp_path, monkeypatch):
    monkeypatch.setattr(reports, "_REPORTS_DIR", tmp_path)
    made = reports.generate_report(conn, run_id)
    return open(made["htmlPath"], encoding="utf-8").read()


def test_report_carries_labelled_ai_text_and_drops_what_it_cannot_back(db, tmp_path, monkeypatch):
    conn, run_id, finding_id = db
    seen = []
    monkeypatch.setattr(service, "call_llm", _answers({
        "summary": "One medium issue, linked to CVE-2099-0001. <script>x()</script>",
        "advice": [{"findingId": finding_id, "fix": "Send a Content-Security-Policy header."},
                   {"findingId": "F-9999", "fix": "Invented finding."}],
    }, seen))
    html = _report_html(conn, run_id, tmp_path, monkeypatch)
    assert "Send a Content-Security-Policy header." in html
    assert "Invented finding." not in html
    assert "CVE-2099-0001" not in html
    assert "<script>x()" not in html
    assert "Written by AI (gemini:test)" in html
    assert seen[0]["mode"] == "LIVE" and seen[0]["run_id"] == run_id


def test_report_is_still_written_when_the_model_is_down(db, tmp_path, monkeypatch):
    conn, run_id, _ = db
    monkeypatch.setattr(service, "call_llm", _down)
    html = _report_html(conn, run_id, tmp_path, monkeypatch)
    assert "CSP header not set" in html
    assert "No AI text in this report" in html
    assert "Written by AI (" not in html


def test_explaining_a_finding_changes_nothing_about_it(db, monkeypatch):
    conn, _, finding_id = db
    monkeypatch.setattr(service, "call_llm", _answers(
        {"explanation": "The page sends no policy.", "fix": "Add one.",
         "severity": "critical", "status": "confirmed"}))
    before = get_finding(conn, finding_id)
    answer = service.explain_finding(conn, finding_id)
    assert answer == {"explanation": "The page sends no policy.", "fix": "Add one.",
                      "model": "gemini:test", "mode": "LIVE"}
    assert get_finding(conn, finding_id) == before


def test_only_targets_written_in_the_sentence_are_suggested(monkeypatch):
    monkeypatch.setattr(service, "call_llm", _answers(
        {"targets": ["10.0.0.5", "evil.example.com", "10.0.0.50"], "tools": ["zap", "metasploit"]}))
    answer = service.suggest_scan("check the website on 10.0.0.50 please")
    assert answer["targets"] == ["10.0.0.50"]
    assert answer["tools"] == ["zap"]


def test_juice_shop_means_the_lab_address(monkeypatch):
    monkeypatch.setattr(service, "call_llm", _answers(
        {"targets": ["http://localhost:3001"], "tools": []}))
    assert service.suggest_scan("Scan Juice Shop")["targets"] == ["http://localhost:3001"]
    assert service.suggest_scan("scan my router")["targets"] == []
