def make_finding(**overrides):
    return {
        "runId": "R-0001",
        "title": "Server side request forgery in search box",
        "asset": {"host": "192.0.2.77", "port": 8080, "protocol": "tcp"},
        "sources": [{"tool": "zap", "ruleId": "40018", "mode": "LIVE"}],
        "evidence": [{"tool": "zap", "runId": "R-0001", "rawRef": "alerts.json#alerts[3]",
                      "excerpt": "search box echoed user input", "capturedAt": "2026-11-03T10:00:00Z",
                      "sha256": "a" * 64}],
        "cwe": ["CWE-89"],
        "cve": ["CVE-2024-1234"],
        "severity": "medium",
        "status": "suspected",
        **overrides,
    }


def test_dedupe_key_same_issue_same_asset():
    from app.features.dedupe.schemas import make_dedupe_key
    f1 = make_finding()
    f2 = make_finding()  # identical
    key1 = make_dedupe_key(f1)
    key2 = make_dedupe_key(f2)
    assert key1 == key2


def test_dedupe_key_different_assets():
    from app.features.dedupe.schemas import make_dedupe_key
    f1 = make_finding(asset={"host": "192.0.2.77", "port": 8080})
    f2 = make_finding(asset={"host": "192.0.2.78", "port": 8080})
    key1 = make_dedupe_key(f1)
    key2 = make_dedupe_key(f2)
    assert key1 != key2


def test_merge_same_dedupe_key_merge_sources():
    from app.features.dedupe.schemas import merge_findings
    existing = make_finding(sources=[{"tool": "zap", "ruleId": "40018", "mode": "LIVE"}])
    new_ = make_finding(sources=[{"tool": "nikto", "ruleId": "50020", "mode": "LIVE"}])
    existing["title"] = "Server side request forgery in search box"
    new_["title"] = "Server side request forgery in search box"
    merged = merge_findings(existing, new_)
    assert len(merged["sources"]) == 2  # both sources present, no dupes


def test_merge_different_dedupe_key_returns_new():
    from app.features.dedupe.schemas import merge_findings
    existing = make_finding(asset={"host": "192.0.2.77"})
    new_ = make_finding(asset={"host": "192.0.2.78"})
    merged = merge_findings(existing, new_)
    assert merged["asset"]["host"] == "192.0.2.78"


def test_merge_evidence_dedup_by_sha256():
    from app.features.dedupe.schemas import merge_findings
    existing = make_finding(evidence=[{"sha256": "aaa"}])
    new_ = make_finding(evidence=[{"sha256": "aaa"}, {"sha256": "bbb"}])
    merged = merge_findings(existing, new_)
    assert len(merged["evidence"]) == 2  # "aaa" kept once, "bbb" added


def test_dedupe_key_with_different_cwe():
    from app.features.dedupe.schemas import make_dedupe_key
    f1 = make_finding(cwe=["CWE-89"])
    f2 = make_finding(cwe=["CWE-79"])
    key1 = make_dedupe_key(f1)
    key2 = make_dedupe_key(f2)
    assert key1 != key2  # different cwe should give different key