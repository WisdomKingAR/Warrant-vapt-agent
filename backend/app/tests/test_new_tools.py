"""WhatWeb, testssl.sh and Nuclei. The first two parse real captures from the lab."""

import json
import subprocess
from pathlib import Path

import pytest

from app.features.adapters.nuclei.parser import parse_nuclei
from app.features.adapters.testssl.parser import parse_testssl
from app.features.adapters.whatweb.parser import parse_whatweb
from app.features.evidence import service as evidence_svc
from app.features.findings.api import store_finding
from app.features.gateway.service import PROFILES
from app.features.planner.api import PlannerInput, get_next_proposal
from app.features.runs.adapters import ADAPTERS
from app.shared import dockertool
from app.shared.db import connect, create_tables
from app.shared.hashing import sha256_hex

FIXTURES = Path(__file__).resolve().parents[3] / "fixtures"

NUCLEI_LINE = json.dumps({
    "template-id": "http-missing-security-headers", "matcher-name": "content-security-policy",
    "info": {"name": "HTTP Missing Security Headers", "severity": "info", "description": "d",
             "classification": {"cve-id": None, "cwe-id": ["cwe-693"]}},
    "matched-at": "http://localhost:3001",
    "request": "GET / HTTP/1.1\r\nHost: localhost:3001\r\nCookie: s=s3cret\r\n\r\n",
    "response": "HTTP/1.1 200 OK\r\nSet-Cookie: t=s3cret\r\nX-Frame-Options: SAMEORIGIN\r\n\r\n<html>",
}) + "\n"


def _passes(tmp_path, raw, findings):
    conn = connect(":memory:")
    create_tables(conn)
    for finding in findings:
        for ev in finding["evidence"]:
            ev["capturedAt"] = "2026-01-01T00:00:00Z"
        stored = store_finding(conn, finding)
        port = finding["asset"]["port"]
        check = evidence_svc.check_finding(conn, stored["findingId"],
                                           inventory=[{"host": "localhost", "port": port}])
        assert check["passed"], (finding["title"], check)
    conn.close()


def _saved(tmp_path, name):
    raw = (FIXTURES / name).read_text(encoding="utf-8")
    path = tmp_path / name
    path.write_text(raw, encoding="utf-8")
    return raw, str(path), sha256_hex(raw)


def test_whatweb_reports_the_technologies_it_saw(tmp_path):
    raw, ref, sha = _saved(tmp_path, "whatweb_real_juiceshop.json")
    findings = parse_whatweb(raw, "R-1", ref, sha, "http://localhost:3001")
    assert len(findings) == 1 and findings[0]["severity"] == "info"
    assert "OWASP Juice Shop" in findings[0]["observation"]
    assert findings[0]["asset"]["host"] == "localhost"
    _passes(tmp_path, raw, findings)


def test_testssl_keeps_problems_and_skips_passes_and_scan_warnings(tmp_path):
    raw, ref, sha = _saved(tmp_path, "testssl_real_lab.json")
    findings = parse_testssl(raw, "R-1", ref, sha, "https://localhost:3443")
    rules = {f["sources"][0]["ruleId"]: f["severity"] for f in findings}
    assert rules == {"cert_chain_of_trust": "critical", "cert_revocation": "high",
                     "DNS_CAArecord": "low", "HSTS": "low"}
    _passes(tmp_path, raw, findings)


def test_nuclei_quotes_the_request_and_response(tmp_path):
    path = tmp_path / "n.jsonl"
    path.write_text(NUCLEI_LINE, encoding="utf-8")
    finding = parse_nuclei(NUCLEI_LINE, "R-1", str(path), sha256_hex(NUCLEI_LINE),
                           "http://localhost:3001")[0]
    excerpts = [e["excerpt"] for e in finding["evidence"]]
    assert excerpts[0] == "GET / HTTP/1.1" and excerpts[1].startswith("HTTP/1.1 200 OK")
    assert finding["cwe"] == ["CWE-693"]
    _passes(tmp_path, NUCLEI_LINE, [finding])


def _fake_tool(output, seen):
    def run(service, args, *, name, timeout, out_dir=None):
        seen.append((service, args))
        out = next(a for a in args if a.split("=")[-1].startswith("/out/")).split("/out/")[1]
        (out_dir / out).write_text(output, encoding="utf-8")
        return subprocess.CompletedProcess(args, 0, b"", b"")
    return run


def _run(tool, profile, target, monkeypatch, tmp_path, output):
    # Imported here: an older test reloads app modules, and both must be the same copy.
    from app.features.adapters import common
    from app.features.runs.adapters import ADAPTERS

    seen = []
    monkeypatch.setenv("RUN_OUTPUT_DIR", str(tmp_path))
    monkeypatch.setattr(common, "run_tool", _fake_tool(output, seen))
    monkeypatch.setattr(common, "reachable", lambda _url: True)
    result = ADAPTERS[tool]({"actionId": "A-1", "runId": "R-1", "tool": tool, "target": target,
                             "profile": profile, "parameters": {}, "mode": "LIVE"})
    return result, seen


def test_whatweb_is_given_the_ipv4_address_and_an_empty_answer_fails(monkeypatch, tmp_path):
    result, seen = _run("whatweb", "whatwebIdentify", "http://localhost:3001", monkeypatch, tmp_path, "[\n]\n")
    assert seen[0][1][-1] == "http://127.0.0.1:3001"
    assert result["status"] == "failed" and "could not reach" in result["error"]


def test_nuclei_never_saves_credentials_and_leaves_out_harmful_templates(monkeypatch, tmp_path):
    result, seen = _run("nuclei", "nucleiScan", "http://localhost:3001", monkeypatch, tmp_path, NUCLEI_LINE)
    args = seen[0][1]
    assert "dos,intrusive,fuzz,bruteforce" in args and "-no-interactsh" in args
    assert result["status"] == "done"
    assert "s3cret" not in Path(result["rawFilePath"]).read_text(encoding="utf-8")


def test_a_tool_with_no_recording_does_not_pretend_to_replay(tmp_path):
    result = ADAPTERS["testssl"]({"actionId": "A-1", "runId": "R-1", "tool": "testssl", "mode": "REPLAY",
                                  "target": "https://localhost:3443", "profile": "testsslCheck"})
    assert result["status"] == "failed" and result["findings"] == []


def test_nuclei_is_held_and_the_others_run():
    assert PROFILES["nuclei"] == {"nucleiScan": "active"}
    assert PROFILES["whatweb"] == {"whatwebIdentify": "passive"}
    assert PROFILES["testssl"] == {"testsslCheck": "passive"}


@pytest.mark.parametrize("url, tls", [("http://localhost:3001", False), ("https://localhost:3443", True)])
def test_rule_order_with_every_tool(url, tls):
    history, steps = [], []
    while True:
        proposal = get_next_proposal(PlannerInput(
            scope={"targets": [url], "exclusions": []}, profiles={t: list(p) for t, p in PROFILES.items()}, inventory=[], findings=[],
            allowedTools=list(PROFILES), history=history, budgets={}))
        if proposal.decision == "stop":
            break
        steps.append(proposal.profile)
        history.append({"tool": proposal.tool, "profile": proposal.profile, "target": proposal.target})
    passive = ["nmapServiceDetect", "whatwebIdentify", "zapBaseline"]
    assert steps == passive + (["testsslCheck"] if tls else []) + ["niktoDefault", "zapActiveScan", "nucleiScan"]


def test_a_nuclei_run_with_no_match_is_done_not_failed(monkeypatch, tmp_path):
    from app.features.adapters import common
    from app.features.runs.adapters import ADAPTERS

    monkeypatch.setenv("RUN_OUTPUT_DIR", str(tmp_path))
    monkeypatch.setattr(common, "reachable", lambda _url: True)
    monkeypatch.setattr(common, "run_tool",
                        lambda *a, **k: subprocess.CompletedProcess([], 0, b"", b""))
    result = ADAPTERS["nuclei"]({"actionId": "A-1", "runId": "R-1", "tool": "nuclei", "mode": "LIVE",
                                 "target": "http://localhost:3001", "profile": "nucleiScan"})
    assert result["status"] == "done" and result["findings"] == []


@pytest.mark.parametrize("name", ["loop.py", "resume.py"])
def test_results_from_a_scan_stopped_at_its_limit_are_kept(name):
    source = (Path(__file__).resolve().parents[1] / "features" / "runs" / name).read_text(encoding="utf-8")
    assert 'if result.get("findings"):' in source
