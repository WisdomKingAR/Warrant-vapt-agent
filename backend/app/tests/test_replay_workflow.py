from pathlib import Path

from app.features.approvals.service import ApprovalQueue
from app.features.gateway.service import ActionGate, TaintMarker
from app.features.reports import service as reports
from app.features.runs.adapters import ADAPTERS
from app.features.runs.ingest import store_adapter_findings
from app.features.runs.loop import run_loop
from app.features.runs.service import create_run
from app.features.scope.api import register_scope
from app.shared.db import connect, create_tables


def test_replay_scope_to_report_uses_fixtures_and_filters_out_of_scope(tmp_path, monkeypatch):
    from app.features.llm import api as llm_api

    monkeypatch.setenv("LLM_MODE", "REPLAY")
    monkeypatch.delenv("LLM_CACHE_DIR", raising=False)
    monkeypatch.delenv("NMAP_FIXTURE_DIR", raising=False)
    monkeypatch.setattr(reports, "_REPORTS_DIR", tmp_path / "reports")
    monkeypatch.setattr(llm_api, "_DEFAULT_ROUTER", None)

    conn = connect(":memory:")
    create_tables(conn)
    scope = register_scope(
        conn, targets=["192.168.1.1"], exclusions=[], assetImpact={},
        allowedTools=["nmap"], rateLimits={}, actor="test",
    )
    run = create_run(conn, scopeId=scope["scopeId"], request="Fixture replay", mode="REPLAY")
    try:
        reason = run_loop(
            conn, run["runId"], scope["scopeId"],
            ActionGate(conn, scope_id=scope["scopeId"], taints=TaintMarker()),
            ApprovalQueue(conn), ADAPTERS,
        )
        report = reports.generate_report(conn, run["runId"])

        assert reason == "scanComplete"
        assert conn.execute("SELECT COUNT(*) FROM findings WHERE runId = ?", (run["runId"],)).fetchone()[0] == 3
        # The discovery recording also names a host that is not in scope.
        recorded = ADAPTERS["nmap"]({"actionId": "A-9", "runId": run["runId"], "tool": "nmap",
                                     "target": "192.168.1.1", "profile": "nmapDiscovery",
                                     "parameters": {}, "mode": "REPLAY"})
        store_adapter_findings(conn, run["runId"], scope["scopeId"], recorded["findings"])
        assert conn.execute("SELECT COUNT(*) FROM auditEntries WHERE event = 'findingOutOfScope'").fetchone()[0] == 1
        assert report["status"] == "generated"
        assert Path(report["htmlPath"]).is_file()
        assert report.get("pdfPath") is None
        assert report.get("pdfError")
    finally:
        conn.close()
