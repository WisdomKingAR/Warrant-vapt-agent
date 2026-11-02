import re
from typing import Any, Dict, List, Optional

CVE_PATTERN = re.compile(r"^CVE-\d{4}-\d{4,}$")
CWE_PATTERN = re.compile(r"^CWE-\d{1,5}$")

# Risk level mapping from tool severity to base score (docs/02 section 7)
SEVERITY_BASE_SCORES = {
    "info": 0,
    "low": 2.0,
    "medium": 5.0,
    "high": 8.0,
    "critical": 9.5,
}

# Exposure factor mapping
EXPOSURE_MAP = {
    "unauthenticated": 1.0,
    "after_auth": 0.8,
    "not_directly_reachable": 0.5,
}

# Exploitability factor mapping
EXPLOITABILITY_MAP = {
    "exploit_referenced": 1.0,
    "none_known": 0.85,
}

# Asset impact factor mapping (set by analyst at scope time)
ASSET_IMPACT_MAP = {
    "high": 1.0,
    "medium": 0.85,
    "low": 0.7,
}

# Confidence factor mapping
CONFIDENCE_MAP = {
    "confirmed": 1.0,
    "suspected": 0.7,
}


def compute_priority(
    base: float,
    exposure: str,
    exploitability: str,
    asset_impact: str,
    confidence: str,
) -> float:
    """Compute the deterministic risk priority score.

    Formula: priority = min(10, base x exposure x exploitability x assetImpact x confidence)

    All inputs are looked up from the maps defined at module level.
    Unknown string inputs default to 1.0 (neutral multiplier).
    """
    exposure_val = EXPOSURE_MAP.get(exposure, 1.0)
    exploitability_val = EXPLOITABILITY_MAP.get(exploitability, 1.0)
    asset_impact_val = ASSET_IMPACT_MAP.get(asset_impact, 1.0)
    confidence_val = CONFIDENCE_MAP.get(confidence, 1.0)

    raw = base * exposure_val * exploitability_val * asset_impact_val * confidence_val
    return min(10.0, raw)


def validate_risk_inputs(
    base: float,
    exposure: str,
    exploitability: str,
    asset_impact: str,
    confidence: str,
) -> Dict[str, List[str]]:
    """Validate the risk inputs and return any errors.

    Returns {"errors": [...]} or {"errors": []} if valid.
    """
    errors: List[str] = []

    if base < 0:
        errors.append("base score must be non-negative")

    if exposure not in EXPOSURE_MAP:
        errors.append(f"unknown exposure factor: {exposure}")

    if exploitability not in EXPLOITABILITY_MAP:
        errors.append(f"unknown exploitability factor: {exploitability}")

    if asset_impact not in ASSET_IMPACT_MAP:
        errors.append(f"unknown asset impact factor: {asset_impact}")

    if confidence not in CONFIDENCE_MAP:
        errors.append(f"unknown confidence factor: {confidence}")

    return {"errors": errors}