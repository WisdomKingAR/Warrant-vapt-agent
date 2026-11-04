"""Tests for the deterministic evidence checker, docs/12 step 4.2 and docs/04 section 3.

One test per rule:
1. Excerpt rule: excerpt must appear verbatim after whitespace normalization.
2. Integrity rule: raw file sha256 must match the recorded capture hash.
3. CVE rule: a CVE not present in raw output is stripped and the finding flagged,
   not rejected (docs/04 section 3 rule 3).
4. Asset rule: host and port must exist in the run inventory.
5. CWE rule: CWE ids may not come from a model.
6. Severity rule: severity must come from tool output or NVD data.
7. Separation rule: observation and aiInference stay separate.
8. Rejection handling: a rejected finding keeps its reason and stays in the database.
"""

import pytest

from app.shared.db import connect, create_tables
from app.shared.hashing import sha256_hex
from app.shared.clock import utc_now_string
from app.shared.ids import make_id
from app.features.findings.api import store_finding, get_finding
from app.features.evidence import service as evidence_svc


@pytest.fixture()
def db_conn(tmp_path):
    conn = connect(tmp_path / "test_warrant.sqlite3")
    create_tables(conn)
    yield conn
    conn.close()


def setup_run_and_raw(conn, tmp_path, content="Sample raw output with CVE-2021-44228 and port 8080 open"):
    run_id = "R-0001"
    raw_file = tmp_path / "raw_output.txt"
    raw_file.write_text(content, encoding="utf-8")
    file_sha = sha256_hex(content)

    conn.execute(
        "INSERT INTO runs (runId, scopeId, request, mode, status, startedAt) VALUES (?, ?, ?, ?, ?, ?)",
        (run_id, "S-0001", "test scan", "LIVE", "running", utc_now_string()),
    )
    conn.execute(
        "INSERT INTO rawOutputs (rawOutputId, runId, tool, filePath, sha256, capturedAt) VALUES (?, ?, ?, ?, ?, ?)",
        (make_id("W", 1), run_id, "nmap", str(raw_file), file_sha, utc_now_string()),
    )
    conn.commit()
    return run_id, str(raw_file), file_sha


def make_valid_finding_dict(run_id, raw_path, file_sha):
    return {
        "runId": run_id,
        "title": "Vulnerability found",
        "description": "Details here",
        "asset": {"host": "192.168.1.10", "port": 8080, "protocol": "tcp"},
        "sources": [{"tool": "nmap", "ruleId": "101", "mode": "LIVE", "toolSeverity": "medium"}],
        "evidence": [{
            "tool": "nmap",
            "runId": run_id,
            "rawRef": f"{raw_path}#line1",
            "excerpt": "port 8080 open",
            "capturedAt": utc_now_string(),
            "sha256": file_sha,
        }],
        "observation": "port 8080 is listening",
        "severity": "medium",
        "cve": [{"id": "CVE-2021-44228", "origin": "rawToolOutput"}],
        "cwe": ["CWE-89"],
    }


def test_valid_finding_passes_all_rules(db_conn, tmp_path):
    run_id, raw_path, file_sha = setup_run_and_raw(db_conn, tmp_path)
    stored = store_finding(db_conn, make_valid_finding_dict(run_id, raw_path, file_sha))

    inventory = [{"host": "192.168.1.10", "port": 8080}]
    result = evidence_svc.check_finding(db_conn, stored["findingId"], inventory=inventory)

    assert result["passed"] is True
    assert result["rejectionReason"] is None
    assert get_finding(db_conn, stored["findingId"])["status"] != "rejected"


def test_rule_1_missing_excerpt_rejected(db_conn, tmp_path):
    run_id, raw_path, file_sha = setup_run_and_raw(db_conn, tmp_path, content="Nothing relevant here")
    finding_dict = make_valid_finding_dict(run_id, raw_path, file_sha)
    finding_dict["evidence"][0]["excerpt"] = "non-existent excerpt text"
    stored = store_finding(db_conn, finding_dict)

    result = evidence_svc.check_finding(db_conn, stored["findingId"])

    assert result["passed"] is False
    assert "excerpt" in result["rejectionReason"].lower()


def test_rule_2_sha256_mismatch_rejected(db_conn, tmp_path):
    run_id, raw_path, _ = setup_run_and_raw(db_conn, tmp_path)
    finding_dict = make_valid_finding_dict(run_id, raw_path, "c" * 64)
    stored = store_finding(db_conn, finding_dict)

    result = evidence_svc.check_finding(db_conn, stored["findingId"])

    assert result["passed"] is False
    assert "integrity" in result["rejectionReason"].lower()


def test_rule_3_cve_not_in_raw_is_stripped_and_flagged(db_conn, tmp_path):
    run_id, raw_path, file_sha = setup_run_and_raw(db_conn, tmp_path, content="port 8080 open without cves")
    finding_dict = make_valid_finding_dict(run_id, raw_path, file_sha)
    finding_dict["cve"] = [{"id": "CVE-1999-9999", "origin": "rawToolOutput"}]
    stored = store_finding(db_conn, finding_dict)

    result = evidence_svc.check_finding(db_conn, stored["findingId"])

    assert result["passed"] is True
    assert any("CVE-1999-9999" in flag for flag in result.get("flags", []))
    assert get_finding(db_conn, stored["findingId"])["cve"] == []
    assert get_finding(db_conn, stored["findingId"])["status"] != "rejected"


def test_rule_4_asset_not_in_inventory_rejected(db_conn, tmp_path):
    run_id, raw_path, file_sha = setup_run_and_raw(db_conn, tmp_path)
    stored = store_finding(db_conn, make_valid_finding_dict(run_id, raw_path, file_sha))

    inventory = [{"host": "10.0.0.1", "port": 80}]
    result = evidence_svc.check_finding(db_conn, stored["findingId"], inventory=inventory)

    assert result["passed"] is False
    assert "asset" in result["rejectionReason"].lower()


def test_rule_5_cwe_from_model_rejected(db_conn, tmp_path):
    run_id, raw_path, file_sha = setup_run_and_raw(db_conn, tmp_path)
    finding_dict = make_valid_finding_dict(run_id, raw_path, file_sha)
    finding_dict["cwe"] = ["CWE-79"]
    finding_dict["aiInference"] = {"cwe": ["CWE-79"], "note": "likely cross site scripting"}
    stored = store_finding(db_conn, finding_dict)

    result = evidence_svc.check_finding(db_conn, stored["findingId"])

    assert result["passed"] is False
    assert "cwe" in result["rejectionReason"].lower()


def test_rule_6_severity_without_tool_or_nvd_rejected(db_conn, tmp_path):
    run_id, raw_path, file_sha = setup_run_and_raw(db_conn, tmp_path)
    finding_dict = make_valid_finding_dict(run_id, raw_path, file_sha)
    finding_dict["severity"] = "high"
    finding_dict["sources"][0].pop("toolSeverity")
    stored = store_finding(db_conn, finding_dict)

    result = evidence_svc.check_finding(db_conn, stored["findingId"])

    assert result["passed"] is False
    assert "severity" in result["rejectionReason"].lower()


def test_rule_7_observation_merged_into_ai_inference_rejected(db_conn, tmp_path):
    run_id, raw_path, file_sha = setup_run_and_raw(db_conn, tmp_path)
    finding_dict = make_valid_finding_dict(run_id, raw_path, file_sha)
    finding_dict["aiInference"] = {"note": "port 8080 is listening"}
    stored = store_finding(db_conn, finding_dict)

    result = evidence_svc.check_finding(db_conn, stored["findingId"])

    assert result["passed"] is False
    assert "separation" in result["rejectionReason"].lower()


def test_rule_8_rejected_finding_keeps_reason_and_row(db_conn, tmp_path):
    run_id, raw_path, file_sha = setup_run_and_raw(db_conn, tmp_path, content="Nothing relevant here")
    finding_dict = make_valid_finding_dict(run_id, raw_path, file_sha)
    finding_dict["evidence"][0]["excerpt"] = "not in the file"
    stored = store_finding(db_conn, finding_dict)

    result = evidence_svc.check_finding(db_conn, stored["findingId"])

    assert result["passed"] is False
    updated = get_finding(db_conn, stored["findingId"])
    assert updated["status"] == "rejected"
    assert updated["rejectionReason"] == result["rejectionReason"]
    count = db_conn.execute("SELECT COUNT(*) AS n FROM findings").fetchone()["n"]
    assert count == 1


def test_legacy_validation_helpers_remain_compatible():
    res = evidence_svc.validate_evidence({"cwe_id": "CWE-89", "cve": "CVE-2024-1234"})
    assert len(res["errors"]) == 0
