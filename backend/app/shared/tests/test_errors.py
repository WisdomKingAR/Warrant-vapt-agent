"""Tests for the shared error envelope, docs/06 section 7."""

from app.shared.errors import make_error


def test_make_error_uses_the_documented_camel_case_envelope():
    envelope = make_error(
        "outOfScope", "Target is outside the registered scope.",
        details={"target": "10.9.9.9"}, request_id="req-1",
    )
    assert envelope == {
        "error": {
            "code": "outOfScope",
            "message": "Target is outside the registered scope.",
            "details": {"target": "10.9.9.9"},
            "requestId": "req-1",
        }
    }


def test_make_error_defaults_details_to_an_empty_object():
    envelope = make_error("notFound", "No such run.", request_id="req-2")
    assert envelope["error"]["details"] == {}
    assert envelope["error"]["requestId"] == "req-2"


def test_make_error_rejects_secrets_style_message_only_by_discipline():
    # The helper has no redaction magic. Its contract is that callers pass
    # plain, key free messages. This test only pins the passthrough behavior.
    envelope = make_error("internal", "Something failed.", request_id="r")
    assert envelope["error"]["code"] == "internal"
