"""Attach to each ZAP alert the request and response it was raised on.

The excerpts are stored in the raw alert file, so the evidence checker can find
them there. Credentials are replaced before anything is written.
"""

import re
from typing import Any, Dict, List
from urllib.parse import urlsplit

MAX_MESSAGES = 100
_SECRET_HEADER = re.compile(r"(?im)^(set-cookie|authorization|cookie|x-api-key)(\s*:\s*)[^\r\n]+")


def attach_messages(client, alerts: List[Dict[str, Any]]) -> None:
    """Add requestLine and responseHeader to one alert per rule and service.

    The parser reports one finding per rule, built from the first such alert.
    A message ZAP cannot return leaves that alert as it was.
    """
    seen = set()
    for alert in alerts:
        key = (alert.get("pluginId") or alert.get("alertRef"), alert.get("name") or alert.get("alert"),
               urlsplit(alert.get("url") or alert.get("uri") or "").netloc)
        if key in seen or len(seen) >= MAX_MESSAGES:
            continue
        seen.add(key)
        if not alert.get("messageId"):
            continue
        try:
            reply = client.get("/JSON/core/view/message/", params={"id": alert["messageId"]})
            reply.raise_for_status()
            message = reply.json()["message"]
            # The request line only. The rest of the request is ZAP's own headers.
            alert["requestLine"] = message["requestHeader"].split("\r\n", 1)[0]
            alert["responseHeader"] = _SECRET_HEADER.sub(r"\1\2[redacted]", message["responseHeader"]).strip()
        except Exception:  # noqa: BLE001 - evidence detail must not lose the finding
            continue
