"""Tests for redaction before LLM calls. Docs reference: docs/04 section 7."""

from app.features.llm.redaction import redact_text


def test_redact_bearer_token():
    raw = "Request with Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.e30.t-IDN to api"
    redacted = redact_text(raw)
    assert "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9" not in redacted
    assert "Bearer [REDACTED]" in redacted


def test_redact_authorization_header():
    raw = "Authorization: Bearer secret-token-12345678\nNext line"
    redacted = redact_text(raw)
    assert "secret-token-12345678" not in redacted
    assert "[REDACTED]" in redacted


def test_redact_cookie_header():
    raw = "Cookie: session_id=abcdef123456789; tracking=1\nHost: example.com"
    redacted = redact_text(raw)
    assert "abcdef123456789" not in redacted
    assert "Cookie: [REDACTED]" in redacted


def test_redact_api_key_and_secret():
    raw = 'api_key: "ak-998877665544332211" and secret="supersecretvalue123"'
    redacted = redact_text(raw)
    assert "ak-998877665544332211" not in redacted
    assert "supersecretvalue123" not in redacted
    assert "[REDACTED]" in redacted


def test_preserve_target_hosts_and_ips():
    """Target hosts and IP addresses must not be redacted, so planner can reason."""
    raw = "Scan host 192.168.1.1 and target router.local on port 8080"
    redacted = redact_text(raw)
    assert "192.168.1.1" in redacted
    assert "router.local" in redacted
    assert "8080" in redacted


def test_redact_session_id():
    raw = 'User session sessionid="sess-998877665544"'
    redacted = redact_text(raw)
    assert "sess-998877665544" not in redacted
    assert "[REDACTED]" in redacted


def test_redact_private_key():
    raw = (
        "-----BEGIN RSA PRIVATE KEY-----\n"
        "MIIEowIBAAKCAQEA0Y3w8...fake-private-key...\n"
        "-----END RSA PRIVATE KEY-----"
    )
    redacted = redact_text(raw)
    assert "fake-private-key" not in redacted
    assert "[REDACTED PRIVATE KEY]" in redacted

