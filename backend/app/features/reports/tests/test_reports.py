"""Tests for the reports feature, docs/12 step reports.

Tests written first, per session rules. Data used here is synthetic
test data only — no real tool output.
"""

import pytest

from app.shared.db import connect, create_tables
from app.features.reports.service import assemble_report, generate_report

# Required top-level keys in the assembled report dict.
_REQUIRED_SECTIONS = {
    "executiveSummary",
    "methodology",
    "findings",
    "severityDistribution",
    "impactRemediation",
    "limitations",
}


@pytest.fixture()
def conn(tmp_path):
    """In-memory-ish SQLite with all tables created."""
    db = connect(tmp_path / "warrant.sqlite3")
    create_tables(db)
    yield db
    db.close()


@pytest.fixture()
def seeded_run(conn):
    """Insert the minimum rows needed for a valid run and return run_id."""
    conn.execute(
        """INSERT INTO scopes
           (scopeId, targets, exclusions, assetImpact, allowedTools, rateLimits, createdAt)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        ("S-001", '["192.0.2.1"]', "[]", "{}", "[]", "{}", "2026-11-03T10:00:00Z"),
    )
    conn.execute(
        """INSERT INTO runs
           (runId, scopeId, request, mode, status, startedAt)
           VALUES (?, ?, ?, ?, ?, ?)""",
        ("R-0001", "S-001", "scan 192.0.2.1", "LIVE", "done", "2026-11-03T10:00:00Z"),
    )
    conn.commit()
    return "R-0001"


@pytest.fixture()
def run_with_finding(conn, seeded_run):
    """Add one finding and one evidence row to the seeded run."""
    conn.execute(
        """INSERT INTO findings
           (findingId, runId, title, description, assetHost, severity, status,
            sources, cwe, cve, firstSeen, lastSeen)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            "F-0001", seeded_run,
            "Open redirect on /search", "Redirect to external host",
            "192.0.2.1", "medium", "suspected",
            "[]", "[]", "[]",
            "2026-11-03T10:05:00Z", "2026-11-03T10:05:00Z",
        ),
    )
    conn.execute(
        """INSERT INTO evidence
           (evidenceId, findingId, runId, tool, rawRef, excerpt, capturedAt, sha256)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            "EV-0001", "F-0001", seeded_run,
            "zap", "alerts.json#1", "Location: http://evil.example/",
            "2026-11-03T10:05:00Z", "a" * 64,
        ),
    )
    conn.commit()
    return seeded_run


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

def test_assemble_report_has_all_required_sections(conn, seeded_run):
    """assemble_report must return a dict with all 6 required section keys."""
    report = assemble_report(conn, seeded_run)
    missing = _REQUIRED_SECTIONS - report.keys()
    assert not missing, f"Missing sections: {missing}"


def test_assemble_report_unknown_run_raises_value_error(conn):
    """assemble_report must raise ValueError for an unknown run_id."""
    with pytest.raises(ValueError, match="not found"):
        assemble_report(conn, "R-DOES-NOT-EXIST")


def test_assemble_report_severity_distribution_keys(conn, seeded_run):
    """severityDistribution must contain all five severity levels."""
    report = assemble_report(conn, seeded_run)
    dist = report["severityDistribution"]
    for level in ("critical", "high", "medium", "low", "info"):
        assert level in dist, f"Missing severity level: {level}"


def test_assemble_report_with_finding(conn, run_with_finding):
    """A run with one medium finding must appear in the findings section."""
    report = assemble_report(conn, run_with_finding)
    assert len(report["findings"]) == 1
    assert report["findings"][0]["severity"] == "medium"
    assert report["severityDistribution"]["medium"] == 1


def test_generate_report_creates_html_file(conn, seeded_run, tmp_path, monkeypatch):
    """generate_report must write an HTML file to disk."""
    import app.features.reports.service as svc
    # Redirect _REPORTS_DIR to a temporary path so we do not pollute the workspace.
    monkeypatch.setattr(svc, "_REPORTS_DIR", tmp_path / "reports")

    result = generate_report(conn, seeded_run)
    assert result["status"] == "generated"
    from pathlib import Path
    html_file = Path(result["htmlPath"])
    assert html_file.exists(), "HTML file was not created on disk"
    assert html_file.suffix == ".html"


def test_generate_report_html_contains_run_id(conn, seeded_run, tmp_path, monkeypatch):
    """The rendered HTML must contain the run_id."""
    import app.features.reports.service as svc
    monkeypatch.setattr(svc, "_REPORTS_DIR", tmp_path / "reports")

    result = generate_report(conn, seeded_run)
    from pathlib import Path
    content = Path(result["htmlPath"]).read_text(encoding="utf-8")
    assert seeded_run in content, f"run_id {seeded_run!r} not found in rendered HTML"


def test_pdf_endpoint_returns_documented_503_when_renderer_is_unavailable(monkeypatch):
    from fastapi import HTTPException
    from app.features.reports import router

    monkeypatch.setitem(router._REPORT_INDEX, "RPT-TEST", {
        "htmlPath": "missing.html", "pdfPath": None,
        "pdfError": "PDF export is unavailable on this host.",
    })
    with pytest.raises(HTTPException) as exc:
        router.get_report_pdf("RPT-TEST").send(None)

    assert exc.value.status_code == 503
    assert exc.value.detail["error"] == "pdfUnavailable"
