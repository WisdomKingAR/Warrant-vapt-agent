from typing import Any, Dict
from .schemas import validate_evidence


def create_evidence(data: Dict[str, Any]) -> Dict[str, Any]:
    validation = validate_evidence(data)
    if validation["errors"]:
        raise ValueError(validation["errors"])
    # Simulate creation - return the data with an id
    return {"id": "ev-0001", **data}


def get_evidence(evidence_id: str) -> Dict[str, Any]:
    # Simulate fetching from store
    return {"id": evidence_id, "cwe_id": "CWE-89", "cve": "CVE-2024-1234", "status": "Accepted"}