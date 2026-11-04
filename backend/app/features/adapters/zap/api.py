"""Public API for the ZAP adapter. Only this file may be imported by other features.

Docs reference: docs/12 step A2.
"""

from app.features.adapters.zap.runner import run_zap_scan


def run_zap(action: dict) -> dict:
    """Run a ZAP scan for the given action dict.

    Args:
        action: {actionId, runId, tool, target, profile, parameters}

    Returns:
        {status, rawFilePath, sha256, findings, error}
    """
    return run_zap_scan(action)
