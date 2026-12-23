"""Tests for the Nikto adapter. Docs reference: docs/12 step A3.

All tests use REPLAY fixtures from fixtures/. No real nikto binary required.
Results labelled REPLAY per docs/05 section 1.
"""

import os
import subprocess
import shutil
from pathlib import Path
from unittest.mock import patch

import pytest

_HERE = Path(__file__).resolve()
_PROJECT_ROOT = _HERE.parents[6]
_FIXTURES = _PROJECT_ROOT / "fixtures"

_JSON_FIXTURE = _FIXTURES / "nikto_output.json"
_TEXT_FIXTURE = _FIXTURES / "nikto_bad.txt"


# ---------------------------------------------------------------------------
# Parser tests
# ---------------------------------------------------------------------------


def test_parser_json_fixture():
    """Parse JSON fixture. Expect 3 findings all severity info."""
    from app.features.adapters.nikto.parser import parse_nikto_output

    raw = _JSON_FIXTURE.read_text(encoding="utf-8")
    findings = parse_nikto_output(raw, run_id="R001", raw_ref="fixtures/nikto_output.json#nikto-json",
                                   sha256="abc123", target_host="192.168.1.1")

    assert len(findings) == 3
    for f in findings:
        assert f["severity"] == "info"  # Nikto has no severity per docs/05 s3
        assert f["runId"] == "R001"
        assert f["sources"][0]["tool"] == "nikto"
        assert f["evidence"][0]["sha256"] == "abc123"
        assert f["observation"]  # never empty


def test_parser_json_phpMyAdmin_finding():
    """Check phpMyAdmin finding in JSON fixture has correct asset url."""
    from app.features.adapters.nikto.parser import parse_nikto_output

    raw = _JSON_FIXTURE.read_text(encoding="utf-8")
    findings = parse_nikto_output(raw, run_id="R002", raw_ref="ref", sha256="sha",
                                   target_host="192.168.1.1")

    phpmyadmin = next((f for f in findings if "phpMyAdmin" in f["title"]), None)
    assert phpmyadmin is not None
    assert "/phpmyadmin/" in phpmyadmin["asset"].get("url", "")


def test_parser_text_fallback_from_nikto_bad_txt():
    """Text fallback parses '+' lines and skips header lines."""
    from app.features.adapters.nikto.parser import parse_nikto_output

    raw = _TEXT_FIXTURE.read_text(encoding="utf-8")
    # Pass deliberately invalid JSON to force fallback.
    findings = parse_nikto_output(raw, run_id="R003", raw_ref="fixtures/nikto_bad.txt#nikto-text",
                                   sha256="def456", target_host="192.168.1.1")

    # Text fixture has 4 '+' lines. Header lines (Target IP, Server, etc.) are skipped.
    assert len(findings) >= 1
    for f in findings:
        assert f["sources"][0]["mode"] == "IMPORT"
        assert f["severity"] == "info"


def test_parser_empty_input_returns_empty_list():
    """Empty JSON array returns empty findings list."""
    from app.features.adapters.nikto.parser import parse_nikto_output

    findings = parse_nikto_output("[]", run_id="R004", raw_ref="none", sha256="000")
    assert findings == []


# ---------------------------------------------------------------------------
# Runner tests
# ---------------------------------------------------------------------------


def test_runner_replay_json_fixture(tmp_path):
    """Runner reads JSON fixture when NIKTO_FIXTURE_DIR is set."""
    from app.features.adapters.nikto.runner import run_nikto_scan

    shutil.copy(_JSON_FIXTURE, tmp_path / "nikto_output.json")

    action = {"actionId": "A001", "runId": "R005", "tool": "nikto",
               "target": "http://192.168.1.1/", "profile": "niktoDefault"}

    result = run_nikto_scan(action, fixture_dir=str(tmp_path))

    assert result["status"] == "done"
    assert result["mode"] == "REPLAY"
    assert len(result["findings"]) == 3


def test_runner_no_binary_returns_failed(tmp_path):
    """Without nikto binary and no fixture, runner returns failed."""
    from app.features.adapters.nikto.runner import run_nikto_scan

    action = {"actionId": "A002", "runId": "R006", "tool": "nikto",
               "target": "http://192.168.1.1/", "profile": "niktoDefault"}

    with patch("shutil.which", return_value=None):
        result = run_nikto_scan(action, fixture_dir="")

    assert result["status"] == "failed"
    assert result["findings"] == []


def test_runner_unknown_profile_fails():
    """Unknown profile returns status=failed."""
    from app.features.adapters.nikto.runner import run_nikto_scan

    action = {"actionId": "A003", "runId": "R007", "tool": "nikto",
               "target": "http://192.168.1.1/", "profile": "niktoNonExistent"}

    result = run_nikto_scan(action)

    assert result["status"] == "failed"
    assert "unknown profile" in result["error"].lower()


def test_runner_timeout_returns_timedOut(tmp_path):
    """TimeoutExpired from subprocess maps to status=timedOut."""
    from app.features.adapters.nikto.runner import run_nikto_scan

    action = {"actionId": "A004", "runId": "R008", "tool": "nikto",
               "target": "http://192.168.1.1/", "profile": "niktoDefault"}

    def _raise(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd=["nikto"], timeout=600)

    with patch("shutil.which", return_value="/usr/bin/nikto"):
        with patch("subprocess.run", side_effect=_raise):
            result = run_nikto_scan(action, fixture_dir="")

    assert result["status"] == "timedOut"


# ---------------------------------------------------------------------------
# API layer test
# ---------------------------------------------------------------------------


def test_api_delegates_to_runner(tmp_path):
    """Public api.run_nikto delegates to runner and returns its result."""
    from app.features.adapters.nikto.api import run_nikto

    shutil.copy(_JSON_FIXTURE, tmp_path / "nikto_output.json")

    action = {"actionId": "A005", "runId": "R009", "tool": "nikto",
               "target": "http://192.168.1.1/", "profile": "niktoDefault"}

    with patch.dict(os.environ, {"NIKTO_FIXTURE_DIR": str(tmp_path)}):
        result = run_nikto(action)

    assert result["status"] == "done"
    assert len(result["findings"]) == 3



def test_parser_reads_the_real_nikto_2_5_report():
    """Captured 23 Dec 2026 from the project's own Juice Shop, then trimmed."""
    from app.features.adapters.nikto.parser import parse_nikto_output

    raw = (_FIXTURES / "nikto_real_juiceshop.json").read_text(encoding="utf-8")
    findings = parse_nikto_output(raw, run_id="R010", raw_ref="ref", sha256="s",
                                  target_host="http://localhost:3001")

    rules = [f["sources"][0]["ruleId"] for f in findings]
    assert len(rules) == len(set(rules)), "one finding per Nikto rule"
    backup = next(f for f in findings if f["sources"][0]["ruleId"] == "740001")
    assert "3 paths" in backup["title"]
    assert backup["asset"]["host"] == "localhost" and backup["asset"]["port"] == 3001
    assert backup["asset"]["url"].startswith("http://localhost:3001/")
    assert all(f["title"] and f["observation"] in raw for f in findings)
