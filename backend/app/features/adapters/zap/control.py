"""Stop whatever ZAP is doing. ZAP scans in its own daemon, so removing our side is not enough."""

import os

import httpx

from app.features.adapters.zap.profiles import ZAP_API_KEY_ENV, ZAP_BASE_URL_ENV


def stop_zap() -> None:
    base, key = os.environ.get(ZAP_BASE_URL_ENV, ""), os.environ.get(ZAP_API_KEY_ENV, "")
    if not base:
        return
    for view in ("ascan", "spider"):
        try:
            httpx.get(f"{base.rstrip('/')}/JSON/{view}/action/stopAllScans/",
                      params={"apikey": key}, timeout=10)
        except httpx.HTTPError:
            pass  # ZAP is not there, so it is not scanning either
