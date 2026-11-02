def test_evidence_checker_invalid_cwe_format_is_rejected():
    from app.features.evidence.schemas import validate_evidence
    result = validate_evidence({"cwe_id": "not-a-cwe", "cve": "CVE-2024-1234"})
    assert "errors" in result
    assert any("malformed" in e.lower() for e in result["errors"])


def test_evidence_checker_valid_cwe_format_is_accepted():
    from app.features.evidence.schemas import validate_evidence
    result = validate_evidence({"cwe_id": "CWE-89", "cve": "CVE-2024-1234"})
    assert "errors" not in result or len(result.get("errors", [])) == 0


def test_evidence_checker_invalid_cve_format_is_rejected():
    from app.features.evidence.schemas import validate_evidence
    result = validate_evidence({"cwe_id": "CWE-89", "cve": "not-cve"})
    assert "errors" in result
    assert any("malformed" in e.lower() for e in result["errors"])


def test_evidence_checker_valid_cve_format_is_accepted():
    from app.features.evidence.schemas import validate_evidence
    result = validate_evidence({"cwe_id": "CWE-89", "cve": "CVE-2024-1234"})
    assert "errors" not in result or len(result.get("errors", [])) == 0
def test_evidence_checker_valid_cwe_and_cve():
    from app.features.evidence.schemas import validate_evidence
    result = validate_evidence({"cwe_id": "CWE-89", "cve": "CVE-2024-1234"})
    assert "errors" not in result or len(result.get("errors", [])) == 0


def test_evidence_checker_cve_from_raw_only():
    from app.features.evidence.schemas import validate_evidence
    result = validate_evidence({"cwe_id": "CWE-89", "cve": "CVE-2024-5678"})
    # CVE from nvd is allowed too
    assert "errors" not in result or len(result.get("errors", [])) == 0


def test_evidence_checker_malformed_cwe_rejected():
    from app.features.evidence.schemas import validate_evidence
    result = validate_evidence({"cwe_id": "not-a-cwe", "cve": "CVE-2024-1234"})
    assert "errors" in result


def test_evidence_checker_rejected_status_needs_reason():
    from app.features.evidence.schemas import validate_evidence
    result = validate_evidence({"status": "Rejected"})
    assert "errors" in result
    assert any("reason" in e.lower() for e in result["errors"])


def test_evidence_checker_rejected_with_reason_ok():
    from app.features.evidence.schemas import validate_evidence
    result = validate_evidence({"status": "Rejected", "rejectionReason": "test reason"})
    assert "errors" not in result or len(result.get("errors", [])) == 0


def test_evidence_checker_finding_round_trip():
    from app.features.evidence.service import create_evidence, get_evidence
    ev = create_evidence({"cwe_id": "CWE-89", "cve": "CVE-2024-1234", "status": "Accepted"})
    fetched = get_evidence(ev["id"])
    assert fetched["cwe_id"] == ev["cwe_id"]
    assert fetched["cve"] == ev["cve"]
    assert fetched["status"] == ev["status"]