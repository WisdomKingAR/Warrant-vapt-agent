"""Rules of different tools that report the same problem.

Only listed pairs are merged. A wrong merge hides a finding, so anything not
listed stays separate.
"""

from typing import Optional

_HEADERS = "http-missing-security-headers:"

_ISSUES = {
    "wildcardCors": [("zap", "10098"), ("nikto", "999986")],
    "noContentPolicy": [("zap", "10038"), ("nuclei", _HEADERS + "content-security-policy")],
    "noStrictTransport": [("zap", "10035"), ("nikto", "013587"),
                          ("nuclei", _HEADERS + "strict-transport-security"), ("testssl", "HSTS")],
    "recruitingHeader": [("nikto", "999100"), ("nuclei", "x-recruiting-header")],
    "robotsFile": [("nikto", "999996"), ("nuclei", "robots-txt"), ("nuclei", "robots-txt-endpoint")],
}


def issue_of(tool: str, rule: str, title: str) -> Optional[str]:
    """The shared problem a rule reports, or None when it stands alone."""
    if tool == "zap":
        rule = rule.split("-")[0]  # 10038-1 is a variant of 10038
    # Nikto uses one rule for every unusual header, so the header must be named.
    if (tool, rule) == ("nikto", "999100") and "x-recruiting" not in title.lower():
        return None
    return next((issue for issue, rules in _ISSUES.items() if (tool, rule) in rules), None)
