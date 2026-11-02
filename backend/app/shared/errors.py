"""Error envelope builders, shape fixed by docs/06 section 7.

Errors carry no secrets, no raw tool output and no stack traces. Callers are
responsible for the discipline; this module only fixes the shape.
"""

from typing import Any, Mapping, Optional


def make_error(
    code: str,
    message: str,
    *,
    details: Optional[Mapping[str, Any]] = None,
    request_id: str,
) -> dict:
    return {
        "error": {
            "code": code,
            "message": message,
            "details": dict(details or {}),
            "requestId": request_id,
        }
    }
