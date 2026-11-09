"""Tests for the nmap adapter. Docs reference: docs/12 step A1.

All tests use REPLAY fixtures from fixtures/. No real nmap binary is required.
Results labelled REPLAY per docs/05 section 1.
"""

import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest

# Fixture paths relative to project root. Tests are run from the project root or
# backend/ directory. We resolve by searching up from this file.
_HERE = Path(__file__).resolve()
_PROJECT_ROOT = _HERE.parents[6]  # adapters/nmap/tests -> ... -> project root
_FIXTURES = _PROJECT_ROOT / "fixtures"

_DISCOVERY_XML = _FIXTURES / "nmap_discovery.xml"
_SERVICE_XML = _FIXTURES / "nmap_service.xml"


# ---------------------------------------------------------------------------
# Parser tests (REPLAY: fixture-based, no binary needed)
# ---------------------------------------------------------------------------


def test_parser_discovery_fixture():
    """Parse discovery fixture. Expect 2 findings: port 80 on .1 and host-up on .10."""
    from app.features.adapters.nmap.parser import parse_nmap_xml

    xml = _DISCOVERY_XML.read_text(encoding="utf-8")
    findings = parse_nmap_xml(xml, run_id="R001", raw_ref="fixtures/nmap_discovery.xml#nmap-xml", sha256="abc123")

    assert len(findings) == 2  # one open-port finding for .1, one host-up for .10

    hosts = {f["asset"]["host"] for f in findings}
    assert "192.168.1.1" in hosts
    assert "192.168.1.10" in hosts

    port_finding = next(f for f in findings if f["asset"]["host"] == "192.168.1.1")
    assert port_finding["asset"]["port"] == 80
    assert port_finding["severity"] == "info"
    assert "192.168.1.1" in port_finding["title"]
    # Evidence quotes raw XML; analyst-facing observation remains the parsed banner.
    assert port_finding["evidence"][0]["excerpt"] in xml
    assert port_finding["evidence"][0]["excerpt"] != port_finding["observation"]
    assert port_finding["evidence"][0]["sha256"] == "abc123"
    host_finding = next(f for f in findings if f["asset"]["host"] == "192.168.1.10")
    assert host_finding["evidence"][0]["excerpt"] in xml


def test_parser_service_fixture():
    """Parse service fixture. Ports 22/80/8080 open, 443 closed. Expect 3 findings."""
    from app.features.adapters.nmap.parser import parse_nmap_xml

    xml = _SERVICE_XML.read_text(encoding="utf-8")
    findings = parse_nmap_xml(xml, run_id="R002", raw_ref="fixtures/nmap_service.xml#nmap-xml", sha256="def456")

    assert len(findings) == 3  # 22, 80, 8080 — 443 closed so excluded

    ports = {f["asset"]["port"] for f in findings}
    assert 22 in ports
    assert 80 in ports
    assert 8080 in ports
    assert 443 not in ports  # closed, must be excluded

    for f in findings:
        assert f["asset"]["host"] == "192.168.1.1"
        assert f["runId"] == "R002"
        assert len(f["evidence"]) == 1
        assert f["evidence"][0]["sha256"] == "def456"
        assert f["evidence"][0]["excerpt"] in xml
        assert f["sources"][0]["tool"] == "nmap"


def test_parser_malformed_xml_raises():
    """Malformed XML must raise ValueError, never silently produce empty list."""
    from app.features.adapters.nmap.parser import parse_nmap_xml

    with pytest.raises(ValueError, match="malformed nmap XML"):
        parse_nmap_xml("<<not xml at all>>", run_id="R003", raw_ref="none", sha256="000")


# ---------------------------------------------------------------------------
# Runner tests (mock subprocess and shutil.which)
# ---------------------------------------------------------------------------


def test_runner_no_binary_returns_failed(tmp_path):
    """If nmap binary is absent the runner must return status=failed, no exception."""
    from app.features.adapters.nmap.runner import run_nmap_subprocess

    action = {"actionId": "A001", "runId": "R004", "tool": "nmap",
               "target": "192.168.1.0/24", "profile": "nmapDiscovery"}

    with patch("shutil.which", return_value=None):
        result = run_nmap_subprocess(action, tmp_path)

    assert result["status"] == "failed"
    assert "not available" in result["error"].lower() or "not found" in result["error"].lower()
    assert result["findings"] == []


def test_runner_timeout_returns_timedOut(tmp_path):
    """If subprocess raises TimeoutExpired the runner must return status=timedOut."""
    from app.features.adapters.nmap.runner import run_nmap_subprocess

    action = {"actionId": "A002", "runId": "R005", "tool": "nmap",
               "target": "192.168.1.1", "profile": "nmapServiceDetect"}

    def _raise_timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd=["nmap"], timeout=300)

    with patch("shutil.which", return_value="/usr/bin/nmap"):
        with patch("subprocess.run", side_effect=_raise_timeout):
            result = run_nmap_subprocess(action, tmp_path)

    assert result["status"] == "timedOut"
    assert result["findings"] == []


def test_runner_unknown_profile_returns_failed(tmp_path):
    """Unknown profile name must return status=failed immediately."""
    from app.features.adapters.nmap.runner import run_nmap_subprocess

    action = {"actionId": "A003", "runId": "R006", "tool": "nmap",
               "target": "192.168.1.1", "profile": "nmapNonExistent"}

    result = run_nmap_subprocess(action, tmp_path)

    assert result["status"] == "failed"
    assert "unknown profile" in result["error"].lower()


# ---------------------------------------------------------------------------
# API layer test (thin wrapper over runner)
# ---------------------------------------------------------------------------


def test_api_no_binary_fails_cleanly(tmp_path, monkeypatch):
    """Public api.run_nmap must propagate failed status when binary absent."""
    import os
    from app.features.adapters.nmap.api import run_nmap

    monkeypatch.setenv("RUN_OUTPUT_DIR", str(tmp_path))

    with patch("shutil.which", return_value=None):
        result = run_nmap({
            "actionId": "A004", "runId": "R007", "tool": "nmap",
            "target": "192.168.1.1", "profile": "nmapDiscovery",
        })

    assert result["status"] == "failed"
    assert result["findings"] == []
