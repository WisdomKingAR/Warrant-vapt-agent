"""False file findings, readable titles, repeats, coverage and order in the report."""

import json
import time

import httpx
import pytest

from app.features.adapters.nikto import softfail
from app.features.adapters.nikto.parser import parse_nikto_output
from app.features.reports.service import assemble_report
from app.features.runs.ingest import store_adapter_findings
from app.shared import watch
from app.shared.db import connect, create_tables
from app.shared.hashing import sha256_hex

_RAW = ('[{"host":"localhost","port":"3001","vulnerabilities":['
        '{"id": "740001","method":"HEAD","url":"/archive.cer","msg":"Potentially interesting backup/cert file found. ."},'
        '{"id": "999996","method":"GET","url":"/robots.txt","msg":"contains 1 entry which should be manually viewed."},'
        '{"id": "999100","method":"GET","url":"/","msg":"Uncommon header found."}]}]')


def _parse(catchall=None):
    return parse_nikto_output(_RAW, "R-1", "f#nikto-json", sha256_hex(_RAW),
                              target_host="http://localhost:3001", catchall=catchall)


def test_a_file_that_is_only_the_home_page_is_rejected_with_the_reason():
    found = {f["asset"]["url"].rsplit("3001", 1)[1]: f for f in _parse(lambda p: p == "/archive.cer")}
    assert found["/archive.cer"]["status"] == "rejected"
    assert "made up address" in found["/archive.cer"]["rejectionReason"]
    assert found["/robots.txt"]["status"] == "suspected"
    assert found["/"]["status"] == "suspected"


def test_nikto_titles_and_evidence_name_the_path():
    robots = next(f for f in _parse() if f["asset"]["url"].endswith("robots.txt"))
    assert robots["title"].startswith("/robots.txt: ")
    assert '"method":"GET","url":"/robots.txt"' in [e["excerpt"] for e in robots["evidence"]]


def _conn():
    conn = connect(":memory:")
    create_tables(conn)
    conn.execute("INSERT INTO scopes (scopeId, targets, exclusions, assetImpact, allowedTools, createdAt) "
                 "VALUES ('S-1', ?, '[]', '{}', '[]', 'now')", (json.dumps(["http://localhost:3001"]),))
    conn.execute("INSERT INTO runs (runId, scopeId, mode, status, request, startedAt) "
                 "VALUES ('R-1', 'S-1', 'LIVE', 'stopped', 'x', 'now')")
    return conn


def _finding(tmp_path, tool, rule, title, severity="info"):
    path = tmp_path / f"{tool}-{rule}.txt"
    path.write_text(title, encoding="utf-8")
    return {"runId": "R-1", "title": title, "description": title,
            "asset": {"host": "localhost", "port": 3001},
            "sources": [{"tool": tool, "ruleId": rule, "mode": "LIVE", "toolSeverity": severity}],
            "severity": severity, "observation": title, "status": "suspected", "cwe": [], "cve": [],
            "evidence": [{"tool": tool, "runId": "R-1", "rawRef": str(path), "excerpt": title,
                          "capturedAt": "now", "sha256": sha256_hex(title)}]}


def test_the_same_cors_problem_from_two_tools_is_one_finding(tmp_path):
    conn = _conn()
    store_adapter_findings(conn, "R-1", "S-1", [_finding(tmp_path, "zap", "10098", "Cross-Domain Misconfiguration", "medium")])
    store_adapter_findings(conn, "R-1", "S-1", [_finding(tmp_path, "nikto", "999986", "allow-origin is *")])
    report = assemble_report(conn, "R-1")
    assert len(report["findings"]) == 1
    assert [s["tool"] for s in report["findings"][0]["sources"]] == ["zap", "nikto"]
    assert len(report["findings"][0]["evidenceItems"]) == 2


def test_report_puts_the_worst_first_and_keeps_rejected_apart(tmp_path):
    conn = _conn()
    rejected = _finding(tmp_path, "nikto", "1", "not real")
    rejected.update(status="rejected", rejectionReason="same as a made up address")
    store_adapter_findings(conn, "R-1", "S-1", [
        _finding(tmp_path, "nmap", "p", "open port"), rejected,
        _finding(tmp_path, "zap", "2", "no policy header", "medium")])
    report = assemble_report(conn, "R-1")
    assert [f["severity"] for f in report["findings"]] == ["medium", "info"]
    assert [f["title"] for f in report["rejected"]] == ["not real"]
    assert report["executiveSummary"]["totalFindings"] == 2


def test_report_lists_steps_approvals_and_lost_coverage():
    conn = _conn()
    conn.execute("INSERT INTO actions (actionId, runId, tool, target, profile, parameters, actionHash, "
                 "gateDecision, status, error) VALUES ('A-1','R-1','nuclei','http://localhost:3001',"
                 "'nucleiScan','{}','h','HOLD','done','Target stopped answering during this step.')")
    conn.execute("INSERT INTO approvals (approvalId, runId, actionId, tool, target, profile, actionHash, "
                 "decision, approver, reason, requestedAt, decidedAt) VALUES ('P-1','R-1','A-1','nuclei',"
                 "'http://localhost:3001','nucleiScan','h','approved','analyst','lab','t1','t2')")
    report = assemble_report(conn, "R-1")
    step = report["methodology"]["steps"][0]
    assert step["decision"] == "approved" and step["reason"] == "lab" and step["decidedAt"] == "t2"
    assert any("stopped answering" in note for note in report["coverage"])


def test_watch_notes_a_target_that_drops_during_a_step(monkeypatch):
    answers = iter([True, False, True])
    monkeypatch.setattr(watch, "_answers", lambda _url: next(answers, True))
    with watch.TargetWatch("http://localhost:3001", interval=0.01) as seen:
        time.sleep(0.2)
    assert "stopped answering" in seen.note()


def test_watch_says_nothing_about_a_target_that_never_answered(monkeypatch):
    monkeypatch.setattr(watch, "_answers", lambda _url: False)
    with watch.TargetWatch("http://localhost:3001", interval=0.01) as seen:
        time.sleep(0.05)
    assert seen.note() is None


def test_evidence_in_a_file_with_one_json_object_per_line_is_found(tmp_path):
    """Nuclei writes JSONL. With two matches the whole file is not one JSON document."""
    conn = _conn()
    line = json.dumps({"request": "GET /a HTTP/1.1\r\nHost: x\r\n", "response": "HTTP/1.1 200 OK\r\nX: 1\r\n"})
    raw = f"{line}\n{line}\n"
    path = tmp_path / "n.jsonl"
    path.write_bytes(raw.encode())
    finding = _finding(tmp_path, "nuclei", "t", "match")
    finding["evidence"][0].update(rawRef=str(path), excerpt="HTTP/1.1 200 OK\r\nX: 1", sha256=sha256_hex(raw))
    store_adapter_findings(conn, "R-1", "S-1", [finding])
    assert assemble_report(conn, "R-1")["rejected"] == []


def test_the_false_file_check_waits_for_a_target_that_is_restarting(monkeypatch):
    calls = {"n": 0}

    class Client:
        def __init__(self, **_kw):
            pass

        def get(self, url):
            calls["n"] += 1
            if calls["n"] < 3:
                raise httpx.ConnectError("restarting")
            return httpx.Response(200, content=b"home")

    monkeypatch.setattr(softfail.httpx, "Client", Client)
    monkeypatch.setattr(softfail.time, "sleep", lambda _s: None)
    check = softfail.catchall_check("http://localhost:3001")
    assert check is not None and check("/.htpasswd")


@pytest.mark.parametrize("first, second", [
    (("zap", "10038-1", "CSP Header Not Set"), ("nuclei", "http-missing-security-headers:content-security-policy", "a")),
    (("nikto", "013587", "Suggested security header missing: strict-transport-security."),
     ("nuclei", "http-missing-security-headers:strict-transport-security", "b")),
    (("nikto", "999100", "Uncommon header(s) 'x-recruiting' found"), ("nuclei", "x-recruiting-header", "c")),
    (("nikto", "999996", "robots.txt contains 1 entry"), ("nuclei", "robots-txt-endpoint", "d")),
])
def test_overlapping_results_become_one_finding(tmp_path, first, second):
    conn = _conn()
    store_adapter_findings(conn, "R-1", "S-1", [_finding(tmp_path, *first)])
    store_adapter_findings(conn, "R-1", "S-1", [_finding(tmp_path, *second)])
    report = assemble_report(conn, "R-1")
    assert [s["tool"] for s in report["findings"][0]["sources"]] == [first[0], second[0]]
    assert len(report["findings"]) == 1


def test_an_unrelated_uncommon_header_is_not_merged(tmp_path):
    conn = _conn()
    store_adapter_findings(conn, "R-1", "S-1", [
        _finding(tmp_path, "nikto", "999100", "Uncommon header(s) 'x-other' found"),
        _finding(tmp_path, "nuclei", "x-recruiting-header", "X-Recruiting Header")])
    assert len(assemble_report(conn, "R-1")["findings"]) == 2


def test_a_second_tools_evidence_is_checked_before_it_is_added(tmp_path):
    conn = _conn()
    store_adapter_findings(conn, "R-1", "S-1", [_finding(tmp_path, "zap", "10098", "CORS", "medium")])
    invented = _finding(tmp_path, "nikto", "999986", "allow-origin is *")
    invented["evidence"][0]["excerpt"] = "text that is in no file"
    store_adapter_findings(conn, "R-1", "S-1", [invented])
    found = assemble_report(conn, "R-1")["findings"][0]
    assert [s["tool"] for s in found["sources"]] == ["zap"] and len(found["evidenceItems"]) == 1
