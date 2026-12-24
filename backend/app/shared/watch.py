"""Notice a target that stops answering while a scanner is running against it."""

import threading
from typing import Optional

import httpx

from app.shared.targets import has_service_part, web_url


def _answers(url: str) -> bool:
    """False only when the connection is refused or dropped. Slow is not down."""
    try:
        httpx.get(url, verify=False, timeout=10)
    except httpx.TimeoutException:
        return True
    except httpx.HTTPError:
        return False
    return True


class TargetWatch:
    """Ask the web target every few seconds while the block runs.

    A crash that restarts in seconds still leaves a gap, which a check after the
    step would miss. A target that never answered is left to the tool to report.
    """

    def __init__(self, target: str, interval: float = 2.0) -> None:
        self._url = web_url(target) if target and has_service_part(target) else None
        self._interval = interval
        self._stop = threading.Event()
        self._seen_up = False
        self._drops = 0
        self._thread: Optional[threading.Thread] = None

    def _run(self) -> None:
        was_up = False
        while True:
            up = _answers(self._url)
            self._seen_up = self._seen_up or up
            if was_up and not up:
                self._drops += 1
            was_up = up
            if self._stop.wait(self._interval):
                return

    def __enter__(self) -> "TargetWatch":
        if self._url:
            self._thread = threading.Thread(target=self._run, daemon=True)
            self._thread.start()
        return self

    def __exit__(self, *_exc) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=15)

    def note(self) -> Optional[str]:
        if not (self._seen_up and self._drops):
            return None
        return (f"The target stopped answering {self._drops} time(s) during this step. "
                "Coverage may be incomplete.")
