"""Target parsing shared by scope, gateway, planner and adapters.

A target string can be an IP, a CIDR, a hostname, host:port, or an http(s) URL.
Scope decisions look at the host only (host level scope). Adapters use the host,
the port or the full URL, depending on what each tool needs.
"""

import re
from typing import NamedTuple, Optional
from urllib.parse import urlsplit

_HOST_PORT = re.compile(r"^(?P<host>[^:/\s]+):(?P<port>\d{1,5})$")


class ParsedTarget(NamedTuple):
    host: str
    port: Optional[int]
    scheme: Optional[str]


def _check_port(port: Optional[int]) -> Optional[int]:
    if port is not None and not 1 <= port <= 65535:
        raise ValueError("port must be between 1 and 65535")
    return port


def parse_target(raw: str) -> ParsedTarget:
    """Split a target string into host, port and scheme. Raises ValueError."""
    value = (raw or "").strip()
    if not value:
        raise ValueError("empty target")
    if value.startswith("-"):
        raise ValueError("a target cannot start with a dash")
    if "://" in value or value.startswith("["):
        parts = urlsplit(value if "://" in value else "//" + value)
        scheme = parts.scheme.lower() or None
        if scheme not in (None, "http", "https"):
            raise ValueError("only http and https URLs are supported")
        try:
            port = parts.port
        except ValueError as exc:
            raise ValueError("invalid port") from exc
        if not parts.hostname:
            raise ValueError("target has no host")
        return ParsedTarget(parts.hostname.lower().rstrip("."), _check_port(port), scheme)
    match = _HOST_PORT.match(value)
    if match:
        return ParsedTarget(
            match.group("host").lower().rstrip("."),
            _check_port(int(match.group("port"))),
            None,
        )
    return ParsedTarget(value.lower().rstrip("."), None, None)


def has_service_part(raw: str) -> bool:
    """True when the string carries a scheme or a port, not just a host."""
    try:
        parsed = parse_target(raw)
    except ValueError:
        return False
    return parsed.scheme is not None or parsed.port is not None


def web_url(raw: str) -> str:
    """Return scheme://host[:port] for web tools. Defaults to http, or https on 443."""
    parsed = parse_target(raw)
    scheme = parsed.scheme or ("https" if parsed.port == 443 else "http")
    host = f"[{parsed.host}]" if ":" in parsed.host else parsed.host
    return f"{scheme}://{host}" + (f":{parsed.port}" if parsed.port else "")
