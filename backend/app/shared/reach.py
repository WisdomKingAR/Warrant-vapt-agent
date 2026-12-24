"""Does anything answer at a web address? One TCP connection, nothing is sent."""

import socket

from app.shared.targets import has_service_part, parse_target


def answers(target: str, timeout: float = 2.0) -> bool:
    parsed = parse_target(target)
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    # The scanners use IPv4 for localhost, so an app on ::1 alone counts as silent.
    host = "127.0.0.1" if parsed.host == "localhost" else parsed.host
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def silent_services(targets: list) -> list:
    """The web addresses in a scope that nothing answers. Bare hosts are left to Nmap."""
    return [t for t in targets if has_service_part(t) and not answers(t)]
