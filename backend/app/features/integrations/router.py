"""Integrations status matrix — GET /integrations."""

from fastapi import APIRouter, status

router = APIRouter(prefix="/integrations", tags=["integrations"])

# Static matrix. Honesty labels per AGENTS.md.
MATRIX = [
    {"tool": "Nmap",        "status": "implemented", "mode": "LIVE",   "notes": "Profiles: nmapDiscovery, nmapServiceDetect"},
    {"tool": "OWASP ZAP",   "status": "implemented", "mode": "LIVE",   "notes": "Profiles: zapBaseline, zapActiveScan"},
    {"tool": "Nikto",       "status": "implemented", "mode": "LIVE",   "notes": "Profile: niktoDefault"},
    {"tool": "OpenVAS",     "status": "planned",     "mode": "IMPORT", "notes": "P1 not yet built"},
    {"tool": "Nessus",      "status": "planned",     "mode": "IMPORT", "notes": "P1 commercial"},
    {"tool": "Burp Suite",  "status": "planned",     "mode": "IMPORT", "notes": "P1 commercial"},
    {"tool": "Metasploit",  "status": "unsupported", "mode": "none",   "notes": "Heavy image, some modules unsafe"},
    {"tool": "Nuclei",      "status": "planned",     "mode": "LIVE",   "notes": "P2 not yet built"},
]


@router.get("/", status_code=status.HTTP_200_OK)
async def get_matrix() -> dict:
    return {"integrations": MATRIX}

