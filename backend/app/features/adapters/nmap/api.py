"""Public API for the nmap adapter. Only this file may be imported by other features.

Docs reference: docs/12 step A1.
"""

import os
from pathlib import Path

from app.features.adapters.nmap.runner import run_nmap_subprocess


def run_nmap(action: dict) -> dict:
    """Run an nmap scan for the given action dict.

    Args:
        action: {actionId, runId, tool, target, profile, parameters}

    Returns:
        {status, rawFilePath, sha256, findings, error}
    """
    run_id = action.get("runId", "unknown")
    base_dir = Path(os.getenv("RUN_OUTPUT_DIR", "/tmp/warrant_runs"))
    output_dir = base_dir / run_id
    return run_nmap_subprocess(action, output_dir)

# The longest one step can run, for the progress display.
from app.features.adapters.nmap.profiles import TIMEOUT_SECONDS  # noqa: E402
