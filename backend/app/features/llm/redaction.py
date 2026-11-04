"""Redaction before LLM calls.

Docs reference: docs/04 section 7.
Replaces credentials, tokens, cookies, session ids and authorization
headers with placeholders before any text leaves the machine.
Host names and IP addresses stay intact so the planner can reason.
"""

import re
from typing import List, Tuple

_REDACTION_PATTERNS: List[Tuple[re.Pattern, str]] = [
    # Authorization header
    (re.compile(r"(?i)(authorization:\s*)(?:Bearer\s+)?[A-Za-z0-9_\-\.~+/=]+"), r"\1[REDACTED]"),
    # Bare Bearer tokens
    (re.compile(r"(?i)\bBearer\s+[A-Za-z0-9_\-\.~+/=]{10,}"), "Bearer [REDACTED]"),
    # Cookie and Set-Cookie headers
    (re.compile(r"(?i)(set-cookie:\s*)[^\r\n]+"), r"\1[REDACTED]"),
    (re.compile(r"(?i)(cookie:\s*)[^\r\n]+"), r"\1[REDACTED]"),
    # Common token / secret / password assignments
    (
        re.compile(r"""(?i)(["']?(?:api[_-]?key|secret|token|password)["']?\s*[:=]\s*["'])[A-Za-z0-9_\-\.~+/=]{8,}(["'])"""),
        r"\1[REDACTED]\2",
    ),
    # Session IDs
    (
        re.compile(r"""(?i)(["']?(?:sessionid|session_id|sessid|phpsessid|jsessionid)["']?\s*[:=]\s*["'])[A-Za-z0-9_\-]+(["'])"""),
        r"\1[REDACTED]\2",
    ),
    # PEM Private keys
    (
        re.compile(r"-----BEGIN [A-Z ]+ PRIVATE KEY-----[\s\S]*?-----END [A-Z ]+ PRIVATE KEY-----"),
        "[REDACTED PRIVATE KEY]",
    ),
]


def redact_text(text: str) -> str:
    """Redact sensitive credentials and tokens from text.

    Args:
        text: Input string destined for an LLM prompt or log.

    Returns:
        Sanitized string with sensitive tokens replaced.
    """
    if not text:
        return text

    sanitized = text
    for pattern, replacement in _REDACTION_PATTERNS:
        sanitized = pattern.sub(replacement, sanitized)
    return sanitized

