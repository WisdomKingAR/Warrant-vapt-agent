import re
from typing import Any, Dict, List

CVE_PATTERN = re.compile(r"^CVE-\d{4}-\d{4,}$")
CWE_PATTERN = re.compile(r"^CWE-\d{1,5}$")


def validate_evidence(data: Dict[str, Any]) -> Dict[str, List[str]]:
    errors: List[str] = []

    # Validate cwe_id
    cwe_id = data.get("cwe_id")
    if cwe_id is not None and not CWE_PATTERN.match(str(cwe_id)):
        errors.append("malformed CWE id")

    # Validate cve
    cve = data.get("cve")
    if cve is not None and not CVE_PATTERN.match(str(cve)):
        errors.append("malformed CVE id")

    # Validate status and rejectionReason
    status = data.get("status")
    rejection_reason = data.get("rejectionReason")

    if status == "Rejected" and not rejection_reason:
        errors.append("rejected status requires a reason")

    return {"errors": errors}