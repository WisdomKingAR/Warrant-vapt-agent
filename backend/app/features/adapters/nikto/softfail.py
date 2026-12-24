"""A single page app answers 200 with its home page to any address.

Nikto reads that as "file found". Ask for a made up address first, and treat
every path that returns the same page as not existing.
"""

import time
import uuid
from typing import Callable, Optional

import httpx

_MAX_CHECKS = 150
_WAIT_TRIES = 30  # two seconds apart, a scanned target may be restarting


def catchall_check(base_url: str) -> Optional[Callable[[str], bool]]:
    """A test for one path, or None when the site answers unknown paths honestly."""
    base = base_url.rstrip("/")
    client = httpx.Client(verify=False, timeout=10)
    made_up = None
    for _ in range(_WAIT_TRIES):
        try:
            made_up = client.get(f"{base}/warrant-{uuid.uuid4().hex}.bak")
            break
        except httpx.HTTPError:
            time.sleep(2)
    if made_up is None or made_up.status_code != 200:
        return None
    seen: dict = {}

    def is_catchall(path: str) -> bool:
        # The path comes from scan output. Without a leading slash it could name another host.
        if not path.startswith("/"):
            return False
        if path not in seen:
            if len(seen) >= _MAX_CHECKS:
                return False
            try:
                answer = client.get(base + path)
                seen[path] = answer.status_code == 200 and answer.content == made_up.content
            except (httpx.HTTPError, httpx.InvalidURL):
                seen[path] = False  # not proven false, so keep the finding
        return seen[path]

    return is_catchall
