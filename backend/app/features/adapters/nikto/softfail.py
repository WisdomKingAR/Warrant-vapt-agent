"""A single page app answers 200 with its home page to any address.

Nikto reads that as "file found". Ask for a made up address first, and treat
every path that returns the same page as not existing.

An API is the other case: its 404 repeats the address in JSON, and Nikto reads
its own test text there as an injection. Nothing in such a reply can run.
"""

import time
import uuid
from typing import Callable, Optional

import httpx

_MAX_CHECKS = 1000
_WAIT_TRIES = 30  # two seconds apart, a scanned target may be restarting


def catchall_check(base_url: str) -> Optional[Callable[[str], bool]]:
    """A test for whether one path is a false hit, or None when the site cannot be asked."""
    base = base_url.rstrip("/")
    client = httpx.Client(verify=False, timeout=10)
    made_up = None
    for _ in range(_WAIT_TRIES):
        try:
            made_up = client.get(f"{base}/warrant-{uuid.uuid4().hex}.bak")
            break
        except httpx.HTTPError:
            time.sleep(2)
    if made_up is None or made_up.status_code not in (200, 404):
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
                missing = (answer.status_code == 404
                           and "html" not in answer.headers.get("content-type", "").lower())
                catch_all = (made_up.status_code == 200 and answer.status_code == 200
                             and answer.content == made_up.content)
                seen[path] = missing or catch_all
            except (httpx.HTTPError, httpx.InvalidURL):
                seen[path] = False  # not proven false, so keep the finding
        return seen[path]

    return is_catchall
