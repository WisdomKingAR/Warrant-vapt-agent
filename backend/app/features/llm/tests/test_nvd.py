import json

from app.features.llm import nvd
from app.shared.db import connect, create_tables


def test_replay_lookup_reads_fixture_and_caches(tmp_path, monkeypatch):
    cache_dir = tmp_path / "nvd"
    cache_dir.mkdir()
    cve_id = "CVE-2024-12345"
    expected = {"cveId": cve_id, "description": "Fixture CVE", "cvssScore": 8.1}
    (cache_dir / f"{cve_id}.json").write_text(json.dumps(expected), encoding="utf-8")
    monkeypatch.setenv("NVD_CACHE_DIR", str(cache_dir))
    monkeypatch.setenv("NVD_MODE", "REPLAY")
    conn = connect(tmp_path / "nvd.sqlite3")
    create_tables(conn)
    try:
        assert nvd.lookup_cve(cve_id, conn) == expected
        assert nvd.lookup_cve(cve_id, conn) == expected
        assert conn.execute("SELECT COUNT(*) AS n FROM nvdCache").fetchone()["n"] == 1
    finally:
        conn.close()


def test_missing_and_invalid_lookup_fail_closed(tmp_path, monkeypatch):
    monkeypatch.setenv("NVD_CACHE_DIR", str(tmp_path / "empty"))
    monkeypatch.setenv("NVD_MODE", "REPLAY")
    conn = connect(tmp_path / "empty.sqlite3")
    create_tables(conn)
    try:
        assert nvd.lookup_cve("CVE-2024-12345", conn) is None
        assert nvd.lookup_cve("not-a-cve", conn) is None
        assert conn.execute("SELECT COUNT(*) AS n FROM nvdCache").fetchone()["n"] == 0
    finally:
        conn.close()


def test_nvd_failure_does_not_change_tool_severity(tmp_path, monkeypatch):
    from app.features.evidence import service as evidence
    from app.features.findings.service import get_finding, store_finding
    from app.shared.clock import utc_now_string
    from app.shared.hashing import sha256_hex

    conn = connect(tmp_path / "evidence.sqlite3")
    create_tables(conn)
    raw = "CVE-2024-12345 issue on port 443"
    raw_path = tmp_path / "raw.txt"
    raw_path.write_text(raw, encoding="utf-8")
    digest = sha256_hex(raw)
    conn.execute(
        "INSERT INTO runs (runId, scopeId, request, mode, status, startedAt) VALUES (?, ?, ?, ?, ?, ?)",
        ("R-1", "S-1", "test", "REPLAY", "running", utc_now_string()),
    )
    stored = store_finding(conn, {
        "runId": "R-1", "title": "CVE finding",
        "asset": {"host": "192.0.2.1", "port": 443, "protocol": "https"},
        "sources": [{"tool": "nmap", "ruleId": "cve-12345", "mode": "REPLAY", "toolSeverity": "high"}],
        "evidence": [{"tool": "nmap", "runId": "R-1", "rawRef": str(raw_path),
                      "excerpt": raw, "capturedAt": utc_now_string(), "sha256": digest}],
        "severity": "high", "observation": "CVE-2024-12345 issue",
        "cve": [{"id": "CVE-2024-12345", "origin": "rawToolOutput"}],
    })
    monkeypatch.setattr(evidence, "lookup_cve", lambda *_args, **_kwargs: None)
    try:
        assert evidence.check_finding(conn, stored["findingId"])["passed"] is True
        after = get_finding(conn, stored["findingId"])
        assert after["severity"] == "high"
        assert "unavailable" in after["evidenceNotes"]
    finally:
        conn.close()
