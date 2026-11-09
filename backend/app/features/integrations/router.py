"""Integrations status matrix — GET /integrations."""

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

