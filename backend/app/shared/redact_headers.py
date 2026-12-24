"""Replace credentials in captured HTTP headers before anything is stored."""

import re

_SECRET_HEADER = re.compile(r"(?im)^(set-cookie|authorization|cookie|x-api-key)(\s*:\s*)[^\r\n]+")


def redact_headers(text: str) -> str:
    return _SECRET_HEADER.sub(r"\1\2[redacted]", text)
