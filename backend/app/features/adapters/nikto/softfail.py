"""A single page app answers 200 with its home page to any address.

Nikto reads that as "file found". Ask for a made up address first, and treat
every path that returns the same page as not existing.
"""

import uuid
from typing import Callable, Optional

import httpx

_MAX_CHECKS = 150


def catchall_check(base_url: str) -> Optional[Callable[[str], bool]]:
    """A test for one path, or None when the site answers unknown paths honestly."""
    base = base_url.rstrip("/")
    client = httpx.Client(verify=False, timeout=10)
    try:
        made_up = client.get(f"{base}/warrant-{uuid.uuid4().hex}.bak")
    except httpx.HTTPError:
        return None
    if made_up.status_code != 200:
        return None
    seen: dict = {}

    def is_catchall(path: str) -> bool:
        if path not in seen:
            if len(seen) >= _MAX_CHECKS:
                return False
            try:
                answer = client.get(base + path)
                seen[path] = answer.status_code == 200 and answer.content == made_up.content
            except httpx.HTTPError:
                seen[path] = False  # not proven false, so keep the finding
        return seen[path]

    return is_catchall
