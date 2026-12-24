"""Regression tests for the fixes that make LIVE testing on a local target work.

Each test names the bug it guards. The optional real nmap test is opt in:
set WARRANT_LIVE_TESTS=1 to run it (needs nmap on PATH).
"""

import json
import os
import shutil
import socket
import sqlite3
import threading
from pathlib import Path
from unittest.mock import MagicMock, patch

import httpx
import pytest

from app.features.approvals.service import ApprovalQueue  # noqa: F401  (import check)
from app.features.evidence import service as evidence_svc
from app.features.gateway.service import ActionGate, TaintMarker
from app.features.llm.router import ModelRouter, extract_json
from app.features.runs.loop import run_loop
from app.features.runs.service import create_run
from app.features.scope.service import check_target, register_scope
from app.shared.db import connect, create_tables
from app.shared.hashing import sha256_hex


@pytest.fixture()
def conn(tmp_path):
    c = connect(tmp_path / "fixes.sqlite3")
    create_tables(c)
    yield c
    c.close()


def _scope(conn, targets, exclusions=None, tools=("nmap", "zap")):
    return register_scope(
        conn, targets=list(targets), exclusions=list(exclusions or []), assetImpact={},
        allowedTools=list(tools), rateLimits={}, actor="test",
    )


# ---- scope: URL and host:port entries (a URL used to be rejected outright) ---- #

def test_scope_accepts_url_and_host_port_entries(conn):
    scope = _scope(conn, ["http://localhost:3001", "127.0.0.1:3002"])
    assert scope["targets"] == ["http://localhost:3001", "http://127.0.0.1:3002"]


def test_scope_rejects_garbage_entries(conn):
    for bad in ["ftp://host", "http://", "bad host name", "http://host:99999"]:
        with pytest.raises(ValueError):
            _scope(conn, [bad])


def test_url_target_is_checked_by_its_host(conn):
    scope = _scope(conn, ["http://localhost:3001"])
    resolver = lambda host: ["127.0.0.1"] if host == "localhost" else ["203.0.113.9"]  # noqa: E731
    sid = scope["scopeId"]
    assert check_target(conn, sid, "http://localhost:3001/rest", resolver=resolver)["decision"] == "ALLOW"
    assert check_target(conn, sid, "localhost:3001", resolver=resolver)["decision"] == "ALLOW"
    assert check_target(conn, sid, "http://evil.test:3001", resolver=resolver)["decision"] == "DENY"


def test_address_a_registered_hostname_resolves_to_is_in_scope(conn):
    """nmap reports 127.0.0.1 for localhost. Those findings used to be dropped."""
    scope = _scope(conn, ["http://localhost:3001"])
    resolver = lambda host: ["127.0.0.1", "::1"] if host == "localhost" else [host]  # noqa: E731
    sid = scope["scopeId"]
    assert check_target(conn, sid, "127.0.0.1", resolver=resolver)["decision"] == "ALLOW"
    assert check_target(conn, sid, "10.9.9.9", resolver=resolver)["decision"] == "DENY"


def test_host_name_target_works_when_no_resolver_is_passed(conn):
    """The gateway passes resolver=None. A host name target used to crash with
    'NoneType is not callable', so only IP targets worked outside the tests."""
    scope = _scope(conn, ["localhost"])
    assert check_target(conn, scope["scopeId"], "localhost", resolver=None)["decision"] == "ALLOW"


# ---- gateway: URL targets, bad targets, single address scopes ---- #

def _gate(conn, scope):
    return ActionGate(conn, scope_id=scope["scopeId"], taints=TaintMarker())


def test_gateway_allows_url_target_and_never_crashes_on_bad_ones(conn):
    scope = _scope(conn, ["http://localhost:3001"])
    gate = _gate(conn, scope)
    ok = gate.decide("zap", "http://localhost:3001", "zapBaseline", {}, resolver=lambda h: ["127.0.0.1"])
    assert ok["decision"] == "ALLOW"

    def unresolvable(host):
        raise socket.gaierror("no such host")

    assert gate.decide("nmap", "nowhere.invalid", "nmapDiscovery", {}, resolver=unresolvable)["reason"] == "unresolvableHost"
    assert gate.decide("nmap", "ftp://x", "nmapDiscovery", {}, resolver=lambda h: [])["reason"] == "invalidTarget"


def test_single_address_scope_is_not_treated_as_tool_chosen(conn):
    """A scope of 127.0.0.1 stored as 127.0.0.1/32 made the second action
    'tainted' as soon as a tool output mentioned the same address."""
    scope = _scope(conn, ["127.0.0.1"])
    gate = _gate(conn, scope)
    gate.observe_tool_output({"host": "127.0.0.1", "title": "Open port 3001/tcp on 127.0.0.1"})
    decision = gate.decide("zap", "127.0.0.1", "zapBaseline", {}, resolver=lambda h: [h])
    assert decision["decision"] == "ALLOW"


def test_range_members_found_by_tools_stay_denied(conn):
    scope = _scope(conn, ["192.0.2.0/24"])
    gate = _gate(conn, scope)
    gate.observe_tool_output({"host": "192.0.2.88"})
    decision = gate.decide("nmap", "192.0.2.88", "nmapDiscovery", {}, resolver=lambda h: [h])
    assert decision["decision"] == "DENY"


# ---- nmap arguments ---- #

def test_nmap_arguments():
    from app.features.adapters.nmap.profiles import build_args
    from app.features.adapters.nmap.runner import _ports_argument

    assert build_args("nmapServiceDetect", "3001") == ["-sT", "-sV", "-Pn", "-p", "3001", "-oX"]
    assert build_args("nmapDiscovery", None) == ["-sT", "-Pn", "-F", "-oX"]
    assert build_args("nmapDiscovery", "80,443") == ["-sT", "-Pn", "-p", "80,443", "-oX"]
    assert _ports_argument({"ports": "80, 443"}, None) == "80,443"
    assert _ports_argument({"ports": "80;rm -rf /"}, 3001) == "3001"  # unsafe list ignored
    assert _ports_argument({}, None) is None


def test_nmap_receives_a_bare_host_and_the_port(tmp_path):
    from app.features.adapters.nmap import runner

    seen = {}

    def fake_run(args, **kwargs):
        seen["args"] = args
        raise FileNotFoundError()

    action = {"actionId": "A-1", "runId": "R-1", "tool": "nmap", "mode": "LIVE",
              "target": "http://localhost:3001/", "profile": "nmapServiceDetect", "parameters": {}}
    with patch.object(runner, "run_tool", side_effect=lambda service, args, **kw: fake_run(args)):
        runner.run_nmap_subprocess(action, tmp_path)
    assert seen["args"][-1] == "localhost"
    assert "-p" in seen["args"] and seen["args"][seen["args"].index("-p") + 1] == "3001"


@pytest.mark.skipif(os.getenv("WARRANT_LIVE_TESTS") != "1" or shutil.which("docker") is None,
                    reason="opt in: WARRANT_LIVE_TESTS=1 and Docker running")
def test_real_nmap_finds_a_local_web_port(tmp_path, monkeypatch):
    monkeypatch.setenv("WARRANT_DOCKER", "docker")
    from app.features.adapters.nmap.runner import run_nmap_subprocess

    from http.server import BaseHTTPRequestHandler, HTTPServer

    class Quiet(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok")

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Quiet)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    action = {"actionId": "A-2", "runId": "R-2", "tool": "nmap", "mode": "LIVE",
              "target": f"http://localhost:{port}", "profile": "nmapServiceDetect", "parameters": {}}
    result = run_nmap_subprocess(action, tmp_path)
    server.shutdown()
    assert result["status"] == "done"
    assert any(f["asset"]["port"] == port for f in result["findings"])


# ---- ZAP live: raw output must be saved or every finding is rejected ---- #

class _Resp:
    def __init__(self, data):
        self._data = data

    def json(self):
        return self._data

    def raise_for_status(self):
        return None


class _FakeZapClient:
    ALERT = {"alert": "Content Security Policy Header Not Set", "name": "CSP missing",
             "risk": "Medium", "confidence": "High", "pluginId": "10038", "cweid": "693",
             "url": "http://localhost:3001/", "evidence": '<script src="main.js">',
             "description": "d", "solution": "s", "param": "", "method": "GET"}

    def __init__(self, *args, **kwargs):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def get(self, path, params=None):
        if path.endswith("/spider/action/scan/"):
            return _Resp({"scan": "0"})
        if "status" in path:
            return _Resp({"status": "100"})
        if "recordsToScan" in path:
            return _Resp({"recordsToScan": "0"})
        return _Resp({"alerts": [self.ALERT]})


def test_live_zap_saves_raw_alerts_and_quoted_evidence_passes_the_checker(conn, tmp_path, monkeypatch):
    from app.features.adapters.zap.runner import run_zap_scan

    monkeypatch.setenv("ZAP_BASE_URL", "http://localhost:8090")
    monkeypatch.setenv("ZAP_API_KEY", "k")
    monkeypatch.setenv("RUN_OUTPUT_DIR", str(tmp_path))
    monkeypatch.setattr(httpx, "Client", _FakeZapClient)
    action = {"actionId": "A-3", "runId": "R-3", "tool": "zap", "mode": "LIVE",
              "target": "localhost:3001", "profile": "zapActiveScan", "parameters": {}}
    result = run_zap_scan(action)
    assert result["status"] == "done", result
    assert result["rawFilePath"] and Path(result["rawFilePath"]).exists()
    finding = result["findings"][0]
    # The live API returns risk as text and the address as url. These used to be
    # lost: empty asset, severity info, and the finding failed to store.
    assert finding["severity"] == "medium"
    assert finding["asset"]["url"] == "http://localhost:3001/"
    assert finding["asset"]["host"] == "localhost" and finding["asset"]["port"] == 3001
    from app.features.findings import api as findings_api
    assert findings_api.store_finding(conn, finding)["findingId"]  # no ZAP finding could be stored before
    problem, _ = evidence_svc._check_evidence(conn, {"runId": "R-3"}, finding["evidence"][0])
    assert problem is None  # the excerpt contains double quotes, stored escaped in JSON


def test_every_gateway_profile_exists_in_its_adapter():
    """The gateway knew zapActiveScan while the adapter only knew zapActive, so an
    approved active scan failed with 'unknown profile'."""
    from app.features.adapters.nikto.profiles import PROFILES as nikto_profiles
    from app.features.adapters.nmap.profiles import PROFILES as nmap_profiles
    from app.features.adapters.nuclei.profiles import PROFILES as nuclei_profiles
    from app.features.adapters.testssl.profiles import PROFILES as testssl_profiles
    from app.features.adapters.whatweb.profiles import PROFILES as whatweb_profiles
    from app.features.adapters.zap.profiles import PROFILES as zap_profiles
    from app.features.gateway.service import PROFILES as gate_profiles

    adapter_profiles = {"nmap": nmap_profiles, "zap": zap_profiles, "nikto": nikto_profiles,
                        "whatweb": whatweb_profiles, "testssl": testssl_profiles, "nuclei": nuclei_profiles}
    for tool, names in gate_profiles.items():
        for name in names:
            assert name in adapter_profiles[tool], f"{tool} adapter lacks profile {name}"


# ---- LLM router: fallback, JSON extraction, mode ---- #

def _status_error(code):
    req = httpx.Request("POST", "http://x")
    return httpx.HTTPStatusError("boom", request=req, response=httpx.Response(code, request=req))


def test_extract_json_handles_fences_and_thinking():
    assert extract_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert extract_json('<think>hmm {x}</think>\n{"a": 2}') == {"a": 2}
    assert extract_json('Here you go: {"a": 3} done') == {"a": 3}
    with pytest.raises(ValueError):
        extract_json("no json here")


def test_gemini_failure_falls_back_to_openai_compatible(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "g")
    monkeypatch.setenv("OPENAI_COMPATIBLE_BASE_URL", "http://localhost:11434/v1")
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    router = ModelRouter(cache_dir=tmp_path)

    def gemini_down(*a, **k):
        raise _status_error(503)

    monkeypatch.setattr(router, "_call_gemini_api", gemini_down)
    monkeypatch.setattr(router, "_call_openai_api", lambda *a, **k: ({"decision": "stop"}, 5, 6))
    result, record = router.call_json("planner", "sys", "in", run_id="R-9", mode="LIVE")
    assert result == {"decision": "stop"}
    assert record.label == "LIVE" and record.model.startswith("openai:")


def test_all_providers_failing_reports_each_reason(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "g")
    monkeypatch.setenv("OPENAI_COMPATIBLE_BASE_URL", "http://localhost:11434/v1")
    router = ModelRouter(cache_dir=tmp_path)
    monkeypatch.setattr(router, "_call_gemini_api", lambda *a, **k: (_ for _ in ()).throw(_status_error(404)))
    monkeypatch.setattr(router, "_call_openai_api", lambda *a, **k: (_ for _ in ()).throw(httpx.ConnectError("x")))
    with pytest.raises(RuntimeError) as err:
        router.call_json("planner", "sys", "in", mode="LIVE")
    assert "gemini" in str(err.value) and "HTTP 404" in str(err.value) and "openai" in str(err.value)


def test_live_without_any_provider_says_so(tmp_path, monkeypatch):
    for name in ("GEMINI_API_KEY", "OPENROUTER_API_KEY", "OPENAI_COMPATIBLE_BASE_URL", "QWEN_BASE_URL"):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(RuntimeError, match="LIVE mode needs a model provider"):
        ModelRouter(cache_dir=tmp_path).call_json("planner", "s", "i", mode="LIVE")


def test_run_mode_overrides_the_environment_variable(tmp_path, monkeypatch):
    monkeypatch.setenv("LLM_MODE", "LIVE")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_COMPATIBLE_BASE_URL", raising=False)
    monkeypatch.delenv("QWEN_BASE_URL", raising=False)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    # A REPLAY run must replay even when LLM_MODE says LIVE: a cache miss, not a live call.
    with pytest.raises(Exception) as err:
        ModelRouter(cache_dir=tmp_path).call_json("planner", "s", "i", mode="REPLAY")
    assert "LIVE mode needs" not in str(err.value)


def test_the_old_qwen_names_still_work(tmp_path, monkeypatch):
    for name in ("GEMINI_API_KEY", "OPENROUTER_API_KEY", "OPENAI_COMPATIBLE_BASE_URL", "OPENAI_COMPATIBLE_MODEL"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("QWEN_BASE_URL", "http://localhost:11434/v1")
    monkeypatch.setenv("QWEN_MODEL", "old-model")
    monkeypatch.setenv("LLM_FALLBACK_ORDER", "qwen")
    router = ModelRouter(cache_dir=tmp_path)
    monkeypatch.setattr(router, "_call_openai_api", lambda *a, **k: ({"ok": 1}, 1, 1))
    _, record = router.call_json("planner", "sys", "in", run_id="R-9", mode="LIVE")
    assert record.model == "openai:old-model"


# ---- database migration keeps an existing warrant.db ---- #

def test_create_tables_adds_new_columns_to_an_old_database(tmp_path):
    c = connect(tmp_path / "old.sqlite3")
    create_tables(c)
    c.execute("ALTER TABLE actions DROP COLUMN rationale")
    c.execute("ALTER TABLE runs DROP COLUMN stopDetail")
    c.commit()
    create_tables(c)
    assert "rationale" in {r["name"] for r in c.execute("PRAGMA table_info(actions)")}
    assert "stopDetail" in {r["name"] for r in c.execute("PRAGMA table_info(runs)")}
    c.close()


# ---- loop: the run says why it stopped ---- #

def test_run_records_why_the_planner_failed(conn):
    scope = _scope(conn, ["192.168.1.1"], tools=["nmap"])
    run = create_run(conn, scopeId=scope["scopeId"], request="t", mode="REPLAY")
    sink = type("S", (), {"events": [], "emit": lambda self, e: self.events.append(e)})()
    # Patch the globals of the function under test. Another test reloads app modules.
    failing = MagicMock(side_effect=RuntimeError("REPLAY cache miss"))
    with patch.dict(run_loop.__globals__, {"get_next_proposal": failing}):
        reason = run_loop(conn, run["runId"], scope["scopeId"], _gate(conn, scope),
                          ApprovalQueue(conn), {}, sink=sink)
    assert reason == "errorThreshold"
    row = conn.execute("SELECT stopReason, stopDetail FROM runs WHERE runId = ?", (run["runId"],)).fetchone()
    assert "REPLAY cache miss" in row["stopDetail"]
    assert sink.events[-1]["stopDetail"] == row["stopDetail"]


# ---- CORS on error replies (the "Failed to fetch" bug) ---- #

def test_error_replies_carry_cors_headers():
    from fastapi.testclient import TestClient

    import app.main as main

    async def boom():
        raise RuntimeError("synthetic")

    main.app.add_api_route("/api/_boom", boom, methods=["GET"])
    try:
        client = TestClient(main.app, raise_server_exceptions=False)
        origin = {"Origin": "http://localhost:3100"}
        assert client.get("/api/_boom", headers=origin).headers.get("access-control-allow-origin")
        main._LIMITS_BY_PREFIX["/api/integrations"] = 0
        limited = client.get("/api/integrations/", headers=origin)
        assert limited.status_code == 429
        assert limited.headers.get("access-control-allow-origin")
    finally:
        main._LIMITS_BY_PREFIX["/api/integrations"] = 120
        main.app.router.routes.pop()


def test_zap_that_cannot_reach_the_target_fails_instead_of_reporting_nothing(tmp_path, monkeypatch):
    from app.features.adapters.zap.runner import run_zap_scan

    class Unreachable(_FakeZapClient):
        def get(self, path, params=None):
            if path.endswith("/accessUrl/"):
                raise httpx.HTTPStatusError(
                    "500", request=httpx.Request("GET", "http://x"), response=httpx.Response(500))
            return super().get(path, params)

    monkeypatch.setenv("ZAP_BASE_URL", "http://localhost:8090")
    monkeypatch.setenv("RUN_OUTPUT_DIR", str(tmp_path))
    monkeypatch.setattr(httpx, "Client", Unreachable)
    result = run_zap_scan({"actionId": "A-4", "runId": "R-4", "tool": "zap", "mode": "LIVE",
                           "target": "localhost:3001", "profile": "zapBaseline"})
    assert result["status"] == "failed"
    assert "could not reach" in result["error"]


def test_real_zap_alerts_become_one_finding_per_rule():
    """Captured 23 Dec 2026 from the project's own Juice Shop, then trimmed."""
    from app.features.adapters.zap.parser import parse_zap_alerts

    raw = (Path(__file__).resolve().parents[3] / "fixtures" / "zap_real_juiceshop.json").read_text(
        encoding="utf-8")
    findings = parse_zap_alerts(raw, "R-5", "ref", "s")

    keys = [(f["sources"][0]["ruleId"], f["title"].split(" (")[0]) for f in findings]
    assert len(keys) == len(set(keys)) and len(findings) < len(json.loads(raw))
    repeated = next(f for f in findings if " pages)" in f["title"])
    assert "Pages: http://localhost:3001" in repeated["description"]


def test_zap_cweid_minus_one_means_no_cwe():
    from app.features.adapters.zap.parser import parse_zap_alerts

    alert = dict(_FakeZapClient.ALERT, cweid="-1")
    assert parse_zap_alerts(json.dumps([alert]), "R-6", "ref", "s")[0]["cwe"] == []


def test_nmap_port_table_guess_is_not_reported_as_the_service():
    from app.features.adapters.nmap.parser import parse_nmap_xml

    xml = ('<nmaprun><host><status state="up"/><address addr="127.0.0.1" addrtype="ipv4"/><ports>'
           '<port protocol="tcp" portid="3001"><state state="open"/>'
           '<service name="nessus" method="table" servicefp="%r(GetRequest,&quot;HTTP/1\\.1\\x20200&quot;)"/></port>'
           '<port protocol="tcp" portid="5000"><state state="open"/>'
           '<service name="upnp" method="table"/></port></ports></host></nmaprun>')
    seen = [f["observation"] for f in parse_nmap_xml(xml, "R-7", "ref", "s")]
    assert seen == ["port 3001/tcp open service http",
                    "port 5000/tcp open service upnp (guessed from port number)"]


def test_nmap_reports_the_host_name_the_analyst_typed():
    from app.features.adapters.nmap.parser import parse_nmap_xml

    xml = ('<nmaprun><host><status state="up"/><address addr="127.0.0.1" addrtype="ipv4"/>'
           '<hostnames><hostname name="localhost" type="user"/></hostnames><ports>'
           '<port protocol="tcp" portid="3001"><state state="open"/><service name="http" method="probed"/>'
           '</port></ports></host></nmaprun>')
    finding = parse_nmap_xml(xml, "R-8", "ref", "s")[0]
    assert finding["asset"]["host"] == "localhost"
    assert finding["evidence"][0]["excerpt"] in xml


def test_the_same_finding_from_a_second_scan_is_stored_once(conn, tmp_path):
    from app.features.runs.ingest import store_adapter_findings

    scope = _scope(conn, ["http://localhost:3001"], tools=["zap"])
    raw = tmp_path / "zap.json"
    raw.write_text("evidence-text", encoding="utf-8")

    def finding(title):
        return {"runId": "R-9", "title": title, "severity": "medium", "observation": "evidence-text",
                "asset": {"host": "localhost", "port": 3001, "protocol": "tcp"},
                "sources": [{"tool": "zap", "ruleId": "10038-1", "mode": "LIVE", "toolSeverity": "medium"}],
                "evidence": [{"tool": "zap", "runId": "R-9", "rawRef": str(raw), "excerpt": "evidence-text",
                              "capturedAt": "2026-01-01T00:00:00Z",
                              "sha256": sha256_hex("evidence-text")}]}

    store_adapter_findings(conn, "R-9", scope["scopeId"], [finding("CSP missing (3 pages)")])
    store_adapter_findings(conn, "R-9", scope["scopeId"], [finding("CSP missing (9 pages)")])
    assert conn.execute("SELECT COUNT(*) FROM findings").fetchone()[0] == 1


def test_rules_check_a_web_port_nmap_found_on_a_typed_host(conn, tmp_path):
    """Real gate, no patching. The URL built from Nmap output must not be refused as tainted."""
    from app.features.adapters.nmap.parser import parse_nmap_xml

    scope = _scope(conn, ["localhost"], tools=["nmap", "zap"])
    run = create_run(conn, scopeId=scope["scopeId"], request="t", mode="REPLAY")
    xml = ('<nmaprun><host><status state="up"/><address addr="127.0.0.1" addrtype="ipv4"/>'
           '<hostnames><hostname name="localhost" type="user"/></hostnames><ports>'
           '<port protocol="tcp" portid="9443"><state state="open"/>'
           '<service name="http" tunnel="ssl" method="probed"/></port></ports></host></nmaprun>')
    raw = tmp_path / "nmap.xml"
    raw.write_text(xml, encoding="utf-8")
    taints = TaintMarker()
    adapters = {"nmap": lambda a: {"status": "done",
                                   "findings": parse_nmap_xml(xml, a["runId"], str(raw), sha256_hex(xml))},
                "zap": lambda a: {"status": "done", "findings": []}}
    queue = ApprovalQueue(conn)
    queue.issue_token()

    reason = run_loop(conn, run["runId"], scope["scopeId"],
                      ActionGate(conn, scope_id=scope["scopeId"], taints=taints), queue, adapters)

    rows = conn.execute("SELECT profile, target, status FROM actions ORDER BY rowid").fetchall()
    assert [tuple(r) for r in rows][:2] == [("nmapServiceDetect", "localhost", "done"),
                                            ("zapBaseline", "https://localhost:9443", "done")]
    assert reason == "awaitingApproval"


class _ZapWithMessages(_FakeZapClient):
    ALERT = dict(_FakeZapClient.ALERT, evidence="", messageId="6")

    def get(self, path, params=None):
        if path.endswith("/core/view/message/"):
            return _Resp({"message": {
                "requestHeader": "GET http://localhost:3001/ HTTP/1.1\r\nhost: localhost:3001\r\n"
                                 "cookie: session=s3cret\r\n\r\n",
                "responseHeader": "HTTP/1.1 200 OK\r\nSet-Cookie: token=s3cret; Path=/\r\n"
                                  "X-Frame-Options: SAMEORIGIN\r\n\r\n",
                "responseBody": "<html></html>"}})
        return super().get(path, params)


def test_zap_evidence_is_the_request_and_response_that_triggered_the_alert(conn, tmp_path, monkeypatch):
    from app.features.adapters.zap.runner import run_zap_scan
    from app.features.findings import api as findings_api

    monkeypatch.setenv("ZAP_BASE_URL", "http://localhost:8090")
    monkeypatch.setenv("RUN_OUTPUT_DIR", str(tmp_path))
    monkeypatch.setattr(httpx, "Client", _ZapWithMessages)
    result = run_zap_scan({"actionId": "A-9", "runId": "R-9", "tool": "zap", "mode": "LIVE",
                           "target": "http://localhost:3001", "profile": "zapBaseline", "parameters": {}})

    finding = result["findings"][0]
    excerpts = [e["excerpt"] for e in finding["evidence"]]
    assert excerpts[0] == "GET http://localhost:3001/ HTTP/1.1"
    assert excerpts[1].startswith("HTTP/1.1 200 OK") and "X-Frame-Options" in excerpts[1]
    assert len(excerpts) == 2  # an absent header has no matched text to quote

    stored = findings_api.store_finding(conn, finding)
    check = evidence_svc.check_finding(conn, stored["findingId"],
                                       inventory=[{"host": "localhost", "port": 3001}])
    assert check["passed"], check
    assert "s3cret" not in Path(result["rawFilePath"]).read_text(encoding="utf-8")
