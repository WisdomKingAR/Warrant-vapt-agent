"""Integrations status matrix and readiness check.

GET /integrations/          honest status matrix of every tool
GET /integrations/readiness what is configured on this machine right now
"""

import os
import shutil

import httpx
from fastapi import APIRouter, status

router = APIRouter(prefix="/integrations", tags=["integrations"])

# Static matrix. Honesty labels per AGENTS.md.
MATRIX = [
    {"tool": "Nmap",        "status": "implemented", "mode": "LIVE/REPLAY", "notes": "Profiles implemented; live lab run not verified"},
    {"tool": "OWASP ZAP",   "status": "implemented", "mode": "LIVE/REPLAY", "notes": "Profiles implemented; live lab run not verified"},
    {"tool": "Nikto",       "status": "implemented", "mode": "LIVE/REPLAY", "notes": "Profile implemented; live lab run not verified"},
    {"tool": "Greenbone / OpenVAS", "status": "implemented", "mode": "IMPORT", "notes": "XML parser and scope-checked ingestion fixture-tested"},
    {"tool": "Nessus",      "status": "implemented", "mode": "IMPORT", "notes": "XML parser and scope-checked ingestion fixture-tested"},
    {"tool": "Burp Suite",  "status": "implemented", "mode": "IMPORT", "notes": "XML parser and scope-checked ingestion fixture-tested"},
    {"tool": "NVD CVE enrichment", "status": "implemented", "mode": "REPLAY/LIVE", "notes": "Fixture cache tested; live lookup not exercised"},
    {"tool": "Prompt injection gateway", "status": "tested", "mode": "REPLAY", "notes": "Taint and blocking tests pass; live lab demonstration not run"},
    {"tool": "Metasploit",  "status": "unsupported", "mode": "none",   "notes": "Heavy image, some modules unsafe"},
    {"tool": "Nuclei",      "status": "planned",     "mode": "LIVE",   "notes": "Adapter not implemented"},
]


@router.get("/", status_code=status.HTTP_200_OK)
async def get_matrix() -> dict:
    return {"integrations": MATRIX}


def _zap_status() -> dict:
    base = os.getenv("ZAP_BASE_URL", "").strip()
    if not base:
        return {"configured": False, "reachable": False,
                "problem": "ZAP_BASE_URL is not set in backend/app.env"}
    key = os.getenv("ZAP_API_KEY", "")
    try:
        resp = httpx.get(
            base.rstrip("/") + "/JSON/core/view/version/",
            headers={"X-ZAP-API-Key": key} if key else {}, timeout=2.0,
        )
        if resp.status_code == 200:
            return {"configured": True, "reachable": True,
                    "version": resp.json().get("version")}
        return {"configured": True, "reachable": False,
                "problem": f"ZAP answered HTTP {resp.status_code}. Check ZAP_API_KEY."}
    except (httpx.HTTPError, ValueError):
        return {"configured": True, "reachable": False,
                "problem": f"Cannot reach ZAP at {base}. Is the zap container running?"}


@router.get("/readiness", status_code=status.HTTP_200_OK)
def get_readiness() -> dict:
    """Report which LIVE parts are usable. Never returns a secret, only yes or no."""
    gemini = bool(os.getenv("GEMINI_API_KEY"))
    qwen = bool(os.getenv("QWEN_BASE_URL"))
    openrouter = bool(os.getenv("OPENROUTER_API_KEY"))
    zap = _zap_status()
    tools = {
        "nmap": {"found": shutil.which("nmap") is not None},
        "nikto": {"found": shutil.which("nikto") is not None},
        "zap": zap,
    }
    blockers = []
    if not (gemini or qwen or openrouter):
        blockers.append("No model provider is configured. Set GEMINI_API_KEY, QWEN_BASE_URL "
                        "or OPENROUTER_API_KEY in backend/app.env and restart the backend.")
    if not tools["nmap"]["found"]:
        blockers.append("nmap was not found on PATH. Install it or leave nmap out of the allowed tools.")
    if not zap["reachable"]:
        blockers.append(zap.get("problem", "ZAP is not reachable."))
    return {
        "llm": {
            "envMode": os.getenv("LLM_MODE", "REPLAY").upper(),
            "gemini": gemini, "qwen": qwen, "openrouter": openrouter,
            "fallbackOrder": os.getenv("LLM_FALLBACK_ORDER", "gemini,qwen,openrouter"),
        },
        "tools": tools,
        "liveBlockers": blockers,
        "replayNote": "REPLAY plays one recorded scenario on 192.168.1.1/32. "
                      "Use LIVE to test your own targets such as http://localhost:3001.",
    }

