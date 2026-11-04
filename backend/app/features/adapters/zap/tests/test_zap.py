"""Tests for the ZAP adapter. Docs reference: docs/12 step A2.

All tests use REPLAY fixtures from fixtures/. No live ZAP instance required.
Results labelled REPLAY per docs/05 section 1.
"""

import json
import os
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

_HERE = Path(__file__).resolve()
_PROJECT_ROOT = _HERE.parents[6]
_FIXTURES = _PROJECT_ROOT / "fixtures"

_BASELINE_JSON = _FIXTURES / "zap_baseline_alerts.json"
_ACTIVE_JSON = _FIXTURES / "zap_active_alerts.json"


# ---------------------------------------------------------------------------
# Parser tests (REPLAY: fixture-based, no binary needed)
# ---------------------------------------------------------------------------


def test_parser_baseline_fixture():
    """Parse baseline fixture. Expect 2 findings (medium severity for header issues)."""
    from app.features.adapters.zap.parser import parse_zap_alerts

    raw = _BASELINE_JSON.read_text(encoding="utf-8")
    findings = parse_zap_alerts(raw, run_id="R001", raw_ref="fixtures/zap_baseline_alerts.json#zap-alerts",
                                 sha256="abc123", mode="REPLAY")

    assert len(findings) == 2

    severities = {f["severity"] for f in findings}
    assert severities == {"medium"}  # riskcode 2 = medium

    for f in findings:
        assert f["runId"] == "R001"
        assert f["sources"][0]["tool"] == "zap"
        assert f["sources"][0]["mode"] == "REPLAY"
        assert f["evidence"][0]["sha256"] == "abc123"
        assert f["asset"].get("url")  # must have a URL


def test_parser_active_fixture():
    """Parse active fixture. Expect 3 findings including SQL Injection (high)."""
    from app.features.adapters.zap.parser import parse_zap_alerts

    raw = _ACTIVE_JSON.read_text(encoding="utf-8")
    findings = parse_zap_alerts(raw, run_id="R002", raw_ref="fixtures/zap_active_alerts.json#zap-alerts",
                                 sha256="def456")

    assert len(findings) == 3

    titles = [f["title"] for f in findings]
    assert any("SQL Injection" in t for t in titles)

    sqli = next(f for f in findings if "SQL Injection" in f["title"])
    assert sqli["severity"] == "high"  # riskcode 3
    assert "CWE-89" in sqli["cwe"]
    assert sqli["evidence"][0]["excerpt"] == "Internal Server Error"  # from evidence field
    assert sqli["asset"].get("parameter") == "q"


def test_parser_malformed_json_raises():
    """Malformed JSON must raise ValueError."""
    from app.features.adapters.zap.parser import parse_zap_alerts

    with pytest.raises(ValueError, match="malformed ZAP JSON"):
        parse_zap_alerts("{not valid json", run_id="R003", raw_ref="none", sha256="000")


def test_parser_non_list_raises():
    """JSON that is not a list must raise ValueError."""
    from app.features.adapters.zap.parser import parse_zap_alerts

    with pytest.raises(ValueError, match="must be a list"):
        parse_zap_alerts('{"alerts": []}', run_id="R003", raw_ref="none", sha256="000")


def test_parser_empty_evidence_falls_back_to_alert_name():
    """When evidence field is empty the excerpt must fall back to the alert name."""
    from app.features.adapters.zap.parser import parse_zap_alerts

    alerts = [{"alert": "Missing Header", "name": "Missing Header",
               "riskcode": "2", "confidence": "3", "cweid": "693",
               "evidence": "", "uri": "http://example.com/", "param": ""}]
    raw = json.dumps(alerts)
    findings = parse_zap_alerts(raw, run_id="R004", raw_ref="none", sha256="000")

    assert len(findings) == 1
    assert findings[0]["observation"] == "Missing Header"
    assert findings[0]["evidence"][0]["excerpt"] == "Missing Header"


# ---------------------------------------------------------------------------
# Runner REPLAY tests
# ---------------------------------------------------------------------------


def test_runner_replay_baseline(tmp_path):
    """Runner reads baseline fixture when ZAP_FIXTURE_DIR is set."""
    import shutil
    from app.features.adapters.zap.runner import run_zap_scan

    # Copy fixture to tmp so env var points there.
    shutil.copy(_BASELINE_JSON, tmp_path / "zapBaseline.json")

    action = {"actionId": "A001", "runId": "R005", "tool": "zap",
               "target": "http://192.168.1.1:8080/", "profile": "zapBaseline"}

    result = run_zap_scan(action, fixture_dir=str(tmp_path))

    assert result["status"] == "done"
    assert result["mode"] == "REPLAY"
    assert len(result["findings"]) == 2
    assert result["sha256"] is not None


def test_runner_replay_missing_fixture(tmp_path):
    """Runner returns failed when fixture file is missing."""
    from app.features.adapters.zap.runner import run_zap_scan

    action = {"actionId": "A002", "runId": "R006", "tool": "zap",
               "target": "http://192.168.1.1:8080/", "profile": "zapBaseline"}

    result = run_zap_scan(action, fixture_dir=str(tmp_path))

    assert result["status"] == "failed"
    assert "fixture" in result["error"].lower() or "not found" in result["error"].lower()


def test_runner_unknown_profile_fails():
    """Unknown profile returns status=failed immediately."""
    from app.features.adapters.zap.runner import run_zap_scan

    action = {"actionId": "A003", "runId": "R007", "tool": "zap",
               "target": "http://192.168.1.1:8080/", "profile": "zapNonExistent"}

    result = run_zap_scan(action)

    assert result["status"] == "failed"
    assert "unknown profile" in result["error"].lower()


def test_runner_no_zap_url_fails():
    """Without ZAP_BASE_URL and no fixture dir, runner must return failed."""
    from app.features.adapters.zap.runner import run_zap_scan

    action = {"actionId": "A004", "runId": "R008", "tool": "zap",
               "target": "http://192.168.1.1:8080/", "profile": "zapBaseline"}

    result = run_zap_scan(action, fixture_dir="")  # explicitly no fixture

    assert result["status"] == "failed"
    assert result["findings"] == []


# ---------------------------------------------------------------------------
# API layer test
# ---------------------------------------------------------------------------


def test_api_delegates_to_runner(tmp_path):
    """Public api.run_zap must delegate to runner and return its result."""
    import shutil
    from app.features.adapters.zap.api import run_zap

    shutil.copy(_BASELINE_JSON, tmp_path / "zapBaseline.json")

    action = {"actionId": "A005", "runId": "R009", "tool": "zap",
               "target": "http://192.168.1.1:8080/", "profile": "zapBaseline",
               "fixtureDir": str(tmp_path)}

    # Patch the runner's fixture_dir resolution to use tmp_path.
    with patch.dict(os.environ, {"ZAP_FIXTURE_DIR": str(tmp_path)}):
        result = run_zap(action)

    assert result["status"] == "done"
    assert len(result["findings"]) == 2

