"""Failure tolerant CVE enrichment from the public NVD 2.0 API."""

import json
import os
import re
import threading
import time
from pathlib import Path

import httpx

from app.shared.clock import utc_now_string
from app.shared.db import get_conn

_CVE = re.compile(r"^CVE-\d{4}-\d{4,}$")
_BASE_URL = "https://services.nvd.nist.gov/rest/json/cves/2.0"
_LOCK = threading.Lock()
_LAST_REQUEST = 0.0


def _normalize_response(data: dict, cve_id: str) -> dict | None:
    items = data.get("vulnerabilities")
    if not isinstance(items, list) or not items:
        return None
    cve = items[0].get("cve", {})
    if cve.get("id", "").upper() != cve_id:
        return None
    descriptions = cve.get("descriptions", [])
    description = next((item.get("value", "") for item in descriptions
                        if item.get("lang") == "en"), "")
    metrics = cve.get("metrics", {})
    score = None
    for version in ("cvssMetricV40", "cvssMetricV31", "cvssMetricV30", "cvssMetricV2"):
        entries = metrics.get(version, [])
        if entries:
            score = entries[0].get("cvssData", {}).get("baseScore")
            break
    return {"cveId": cve_id, "description": description, "cvssScore": score}


def _read_fixture(cve_id: str) -> dict | None:
    path = Path(os.getenv("NVD_CACHE_DIR", "fixtures/nvd_cache")) / f"{cve_id}.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if data.get("cveId") != cve_id:
        return None
    return data


def _fetch_live(cve_id: str) -> dict | None:
    global _LAST_REQUEST
    with _LOCK:
        delay = 6 - (time.monotonic() - _LAST_REQUEST)
        if delay > 0:
            time.sleep(delay)
        try:
            headers = {}
            if key := os.getenv("NVD_API_KEY"):
                headers["apiKey"] = key
            response = httpx.get(_BASE_URL, params={"cveId": cve_id},
                                 headers=headers, timeout=10.0)
            response.raise_for_status()
            result = _normalize_response(response.json(), cve_id)
            _LAST_REQUEST = time.monotonic()
            return result
        except Exception:
            _LAST_REQUEST = time.monotonic()
            return None


def lookup_cve(cve_id: str, conn=None) -> dict | None:
    """Return cached or live NVD metadata; never raise or change tool severity."""
    normalized = cve_id.upper()
    if not _CVE.fullmatch(normalized):
        return None
    owned = conn is None
    try:
        conn = conn or get_conn()
        cached = conn.execute("SELECT response FROM nvdCache WHERE cveId = ?", (normalized,)).fetchone()
        if cached:
            return json.loads(cached["response"])
        mode = os.getenv("NVD_MODE", os.getenv("LLM_MODE", "REPLAY")).upper()
        result = _read_fixture(normalized) if mode == "REPLAY" else _fetch_live(normalized)
        if result is not None:
            conn.execute("INSERT OR REPLACE INTO nvdCache (cveId, response, fetchedAt) VALUES (?, ?, ?)",
                         (normalized, json.dumps(result), utc_now_string()))
            conn.commit()
        return result
    except Exception:
        return None
    finally:
        if owned and conn is not None:
            conn.close()
