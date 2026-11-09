import json

from fastapi.exceptions import RequestValidationError
from starlette.requests import Request

from app.main import _unhandled, _validation_error


def _request() -> Request:
    request = Request({
        "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
        "method": "GET", "scheme": "http", "path": "/api/test",
        "raw_path": b"/api/test", "query_string": b"", "headers": [],
        "client": ("127.0.0.1", 1234), "server": ("127.0.0.1", 8000),
    })
    request.state.request_id = "test-request-id"
    return request


def _run(coroutine):
    try:
        coroutine.send(None)
    except StopIteration as result:
        return result.value
    raise AssertionError("handler unexpectedly awaited an event loop")


def test_unexpected_error_is_sanitized_and_correlated():
    response = _run(_unhandled(_request(), RuntimeError("secret token in exception")))
    body = json.loads(response.body)

    assert response.status_code == 500
    assert body["error"]["code"] == "internal"
    assert body["error"]["requestId"] == "test-request-id"
    assert "secret token" not in response.body.decode()


def test_validation_error_returns_sanitized_422_details():
    exc = RequestValidationError([{
        "loc": ("body", "scopeId"), "msg": "Field required", "type": "missing",
        "input": "do not echo this value",
    }])
    response = _run(_validation_error(_request(), exc))
    body = json.loads(response.body)

    assert response.status_code == 422
    assert body["error"]["code"] == "invalidRequest"
    assert body["error"]["details"]["fields"][0]["location"] == ["body", "scopeId"]
    assert "input" not in response.body.decode()
