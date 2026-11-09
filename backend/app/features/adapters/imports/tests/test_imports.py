"""Synthetic parser and import-flow tests, not captured scanner output."""

import hashlib
import json
import pytest
from fastapi import HTTPException

from app.features.adapters.imports import router as imports_router
from app.features.adapters.imports.burp import parse_burp
from app.features.adapters.imports.greenbone import parse_greenbone
from app.features.adapters.imports.nessus import parse_nessus
from app.features.scope.api import register_scope
from app.shared.db import connect, create_tables

GREENBONE = "<report><results><result><host>192.0.2.4</host><port>443/tcp</port><name>TLS issue</name><severity>7.5</severity><description>weak cipher</description></result></results></report>"
NESSUS = '<Report><ReportHost name="192.0.2.4"><ReportItem port="443" pluginName="TLS issue" severity="2"><description>weak cipher</description><cvss3_base_score>7.5</cvss3_base_score></ReportItem></ReportHost></Report>'
BURP = "<issues><issue><name>Cookie flag</name><host ip=\"192.0.2.4\">https://192.0.2.4</host><path>/</path><severity>High</severity><issueDetail>Cookie omitted Secure</issueDetail></issue></issues>"


@pytest.mark.parametrize(("parser", "raw", "tool"), [
    (parse_greenbone, GREENBONE, "openvas"),
    (parse_nessus, NESSUS, "nessus"),
    (parse_burp, BURP, "burp"),
])
def test_parsers_return_import_finding_with_verbatim_evidence(parser, raw, tool):
    result = parser(raw, "R-IMPORT", "raw.xml", hashlib.sha256(raw.encode()).hexdigest())
    assert len(result) == 1
    assert result[0]["sources"][0]["tool"] == tool
    assert result[0]["sources"][0]["mode"] == "IMPORT"
    assert result[0]["evidence"][0]["excerpt"] in raw


@pytest.mark.parametrize("parser", [parse_greenbone, parse_nessus, parse_burp])
def test_parsers_reject_malformed_xml(parser):
    with pytest.raises(ValueError, match="invalidFile"):
        parser("<!DOCTYPE x [<!ENTITY y SYSTEM 'file:///c:/windows/win.ini'>]><x>&y;</x>",
               "R-1", "raw.xml", "0" * 64)


def _multipart(scope_id: str, xml: str) -> tuple[bytes, str]:
    boundary = "warrant-test-boundary"
    body = (
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"scopeId\"\r\n\r\n{scope_id}\r\n"
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"scan.xml\"\r\n"
        f"Content-Type: application/xml\r\n\r\n{xml}\r\n--{boundary}--\r\n"
    ).encode()
    return body, f"multipart/form-data; boundary={boundary}"


@pytest.fixture()
def import_db(tmp_path, monkeypatch):
    path = tmp_path / "imports.sqlite3"
    conn = connect(path)
    create_tables(conn)
    scope = register_scope(conn, targets=["192.0.2.0/24"], exclusions=[],
                           assetImpact={}, allowedTools=["nmap"], rateLimits={}, actor="test")
    conn.close()
    monkeypatch.setenv("DB_PATH", str(path))
    monkeypatch.setattr(imports_router, "_IMPORT_DIR", tmp_path / "uploaded")
    return scope["scopeId"]


def test_import_route_persists_in_scope_findings_and_mode(import_db):
    result = imports_router._ingest("nessus", parse_nessus, import_db,
                                    NESSUS.encode(), NESSUS)
    assert result["mode"] == "IMPORT"
    assert len(result["imported"]) == 1
    from app.shared.db import get_conn
    conn = get_conn()
    try:
        finding = conn.execute("SELECT sources FROM findings").fetchone()
        assert json.loads(finding["sources"])[0]["mode"] == "IMPORT"
        assert conn.execute("SELECT mode FROM runs").fetchone()["mode"] == "IMPORT"
    finally:
        conn.close()


def test_import_route_rejects_out_of_scope_findings(import_db):
    xml = NESSUS.replace("192.0.2.4", "203.0.113.4")
    result = imports_router._ingest("nessus", parse_nessus, import_db,
                                    xml.encode(), xml)
    assert result["imported"] == []
    assert result["rejected"] == [{"host": "203.0.113.4", "reason": "outOfScope"}]


def test_multipart_parser_extracts_named_fields(import_db):
    body, content_type = _multipart(import_db, NESSUS)
    fields = imports_router._multipart_fields(content_type, body)
    assert fields["scopeId"][1].decode() == import_db
    assert fields["file"][0] == "scan.xml"
    assert fields["file"][1].decode() == NESSUS


def test_import_size_limit_is_ten_megabytes():
    assert imports_router.MAX_UPLOAD_BYTES == 10 * 1024 * 1024


def test_import_route_rejects_malformed_xml_before_creating_run(import_db):
    with pytest.raises(ValueError, match="invalidFile"):
        parse_nessus("<broken>", "pending", "pending", "0" * 64)


class _Request:
    def __init__(self, content_type, body, content_length=None):
        self.headers = {"content-type": content_type}
        if content_length is not None:
            self.headers["content-length"] = str(content_length)
        self.body = body

    async def stream(self):
        yield self.body


def _run_without_event_loop(coroutine):
    try:
        coroutine.send(None)
    except StopIteration as result:
        return result.value


def test_upload_endpoint_returns_413_before_reading_oversized_body():
    request = _Request("multipart/form-data; boundary=x", b"", imports_router.MAX_UPLOAD_BYTES + 1)
    with pytest.raises(HTTPException) as exc:
        _run_without_event_loop(imports_router.import_file("nessus", request))
    assert exc.value.status_code == 413


def test_upload_endpoint_returns_400_for_malformed_multipart():
    request = _Request("multipart/form-data; boundary=x", b"not a multipart body")
    with pytest.raises(HTTPException) as exc:
        _run_without_event_loop(imports_router.import_file("nessus", request))
    assert exc.value.status_code == 400
