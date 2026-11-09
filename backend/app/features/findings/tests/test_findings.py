"""Tests for the finding schema and storage, docs/12 step 4.1.

Sample findings here are synthetic test data for shape validation only. They
are not tool output and no tool has produced them.
"""

import pytest
from pydantic import ValidationError

from app.shared.db import connect, create_tables
from app.features.findings import service as findings


@pytest.fixture()
def conn(tmp_path):
    db = connect(tmp_path / "warrant.sqlite3")
    create_tables(db)
    yield db
    db.close()


def sample(**overrides):
    base = {
        "runId": "R-0001",
        "title": "Server side request forgery in search box",
        "asset": {"host": "192.0.2.77", "port": 8080, "protocol": "tcp"},
        "sources": [{"tool": "zap", "ruleId": "40018", "mode": "LIVE"}],
        "evidence": [{
            "tool": "zap", "runId": "R-0001", "rawRef": "alerts.json#alerts[3]",
            "excerpt": "search box echoed user input",
            "capturedAt": "2026-11-03T10:00:00Z", "sha256": "b" * 64,
        }],
        "observation": "The search box reflected the query string in the page body.",
        "severity": "medium",
    }
    base.update(overrides)
    return base


def test_minimal_synthetic_finding_stores_suspected(conn):
    stored = findings.store_finding(conn, sample())
    assert stored["findingId"].startswith("F-")
    assert stored["status"] == "suspected"
    row = findings.get_finding(conn, stored["findingId"])
    assert row["title"] == "Server side request forgery in search box"
    assert row["asset"]["host"] == "192.0.2.77"
    assert row["sources"][0]["tool"] == "zap"


def test_evidence_ids_remain_unique_across_findings(conn):
    first = findings.store_finding(conn, sample())
    second = findings.store_finding(conn, sample(title="Another synthetic finding"))

    first_evidence = findings.get_finding(conn, first["findingId"])["evidence"][0]["evidenceId"]
    second_evidence = findings.get_finding(conn, second["findingId"])["evidence"][0]["evidenceId"]

    assert first_evidence != second_evidence
    assert conn.execute("SELECT COUNT(DISTINCT evidenceId) FROM evidence").fetchone()[0] == 2


def test_missing_required_fields_are_rejected(conn):
    for drop in ("title", "asset", "sources", "evidence"):
        body = sample()
        body.pop(drop)
        with pytest.raises(ValidationError):
            findings.store_finding(conn, body)


def test_cve_must_carry_a_tool_or_nvd_origin(conn):
    with pytest.raises(ValidationError):
        findings.store_finding(conn, sample(cve=[{"id": "CVE-2020-1234", "origin": "model"}]))


def test_cve_accepts_raw_tool_output_origin(conn):
    stored = findings.store_finding(
        conn, sample(cve=[{"id": "CVE-2020-1234", "origin": "rawToolOutput"}])
    )
    row = findings.get_finding(conn, stored["findingId"])
    assert row["cve"][0]["origin"] == "rawToolOutput"


def test_long_title_is_rejected(conn):
    with pytest.raises(ValidationError):
        findings.store_finding(conn, sample(title="x" * 201))


def test_long_excerpt_is_rejected(conn):
    body = sample()
    body["evidence"][0]["excerpt"] = "y" * 1001
    with pytest.raises(ValidationError):
        findings.store_finding(conn, body)


def test_rejected_finding_keeps_record_with_reason(conn):
    body = sample(status="rejected", rejectionReason="excerpt not found in raw output")
    stored = findings.store_finding(conn, body)
    row = findings.get_finding(conn, stored["findingId"])
    assert row["status"] == "rejected"
    assert row["rejectionReason"] == "excerpt not found in raw output"


def test_malformed_cwe_identifier_is_rejected(conn):
    with pytest.raises(ValidationError):
        findings.store_finding(conn, sample(cwe=["not-a-cwe"]))
