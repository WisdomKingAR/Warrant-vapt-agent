"""Public API for the Nikto adapter. Only this file may be imported by other features.

Docs reference: docs/12 step A3.
"""

from app.features.adapters.nikto.runner import run_nikto_scan


def run_nikto(action: dict) -> dict:
    """Run a Nikto scan for the given action dict.

    Args:
        action: {actionId, runId, tool, target, profile, parameters}

    Returns:
        {status, rawFilePath, sha256, findings, error}
    """
    return run_nikto_scan(action)

# The longest one step can run, for the progress display.
from app.features.adapters.nikto.profiles import TIMEOUT_SECONDS  # noqa: E402
