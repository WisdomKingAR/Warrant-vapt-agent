"""Fixed rules over the requests a scanner sent. Secret values are masked first.

A row is tshark's tab separated fields, in the order recorder.FIELDS names them.
Only requests are read, so what a server sets in a reply is not judged.
"""

import json
import re
from typing import Any, Dict, List
from urllib.parse import parse_qsl, urlsplit

from app.features.adapters.common import web_finding
from app.shared.hashing import sha256_hex

_PASSWORD = re.compile(r"passw|passwd|pwd|^pass$", re.I)
_SECRET = re.compile(r"passw|pwd|^pass$|token|secret|api_?key|session|auth|jwt", re.I)
_SESSION = re.compile(r"sess|token|auth|jwt|^sid$|_sid$|connect\.sid", re.I)

# (rule id, title, severity, what it means), in the order they are reported.
RULES = [
    ("password", "Password sent without encryption", "medium",
     "A request carried a password field over plain HTTP."),
    ("authHeader", "Login header sent without encryption", "medium",
     "A request carried an Authorization header over plain HTTP."),
    ("sessionCookie", "Session cookie sent without encryption", "low",
     "A request carried a session cookie over plain HTTP."),
    ("urlSecret", "Secret carried in the web address", "medium",
     "A request put a secret in the web address, where logs and history keep it."),
]


def _body_keys(body: str) -> List[str]:
    """Field names in a form or JSON body. tshark may hand the body over as hex."""
    if len(body) % 2 == 0 and re.fullmatch(r"[0-9a-fA-F]+", body or ""):
        body = bytes.fromhex(body).decode("utf-8", errors="replace")
    try:
        data = json.loads(body)
    except ValueError:
        return [key for key, _ in parse_qsl(body, keep_blank_values=True)]
    keys: List[str] = []

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                keys.append(str(key))
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(data)
    return keys


def _masked(row: str):
    """(one safe line, the rules it breaks) for one request."""
    _, _, method, uri, auth, cookie, body = (row.split("\t") + [""] * 7)[:7]
    broken = set()
    parts = urlsplit(uri)
    query = []
    for pair in parts.query.split("&") if parts.query else []:
        key, _, value = pair.partition("=")
        if value and _SECRET.search(key):
            broken.add("password" if _PASSWORD.search(key) else "urlSecret")
            value = "***"
        query.append(f"{key}={value}")
    line = f"{method} {parts.path}" + (f"?{'&'.join(query)}" if query else "")
    if auth:
        broken.add("authHeader")
        line += f" | Authorization: {auth.split(' ')[0]} ***"
    names = [c.split("=", 1)[0].strip() for c in cookie.split(";") if c.strip()]
    if names:
        if any(_SESSION.search(name) for name in names):
            broken.add("sessionCookie")
        line += " | Cookie: " + "; ".join(f"{name}=***" for name in names)
    keys = _body_keys(body) if body else []
    if keys:
        if any(_PASSWORD.search(key) for key in keys):
            broken.add("password")
        line += " | body: " + "&".join(f"{key}=***" for key in keys[:30])
    # Attack requests carry line breaks and control bytes. One request is one line.
    return re.sub(r"[^\x20-\x7e]", "?", line)[:600], broken


def analyze(rows: List[str], url: str, run_id: str, raw_ref: str) -> Dict[str, Any]:
    """The masked record of the requests, and one finding for each rule broken."""
    lines: Dict[str, None] = {}  # ordered, and the same packet seen twice counts once
    first: Dict[str, str] = {}
    for row in rows:
        line, broken = _masked(row)
        lines[line] = None
        for rule in broken:
            first.setdefault(rule, line)
    text = "".join(f"{line}\n" for line in lines)
    sha = sha256_hex(text)
    findings = [
        web_finding(tool="capture", rule_id=rule, title=title, severity=severity,
                    observation=f"{meaning} The values are masked. A deployed copy behind HTTPS "
                                "would encrypt this.",
                    quotes=[first[rule]], run_id=run_id, raw_ref=raw_ref, sha256=sha, url=url)
        for rule, title, severity, meaning in RULES if rule in first
    ]
    return {"text": text, "findings": findings}
