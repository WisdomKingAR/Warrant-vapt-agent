"""Public API for the testssl adapter. Only this file may be imported by other features."""

from app.features.adapters.testssl.runner import run_testssl_scan as run_testssl

__all__ = ["run_testssl"]

# The longest one step can run, for the progress display.
from app.features.adapters.testssl.profiles import TIMEOUT_SECONDS  # noqa: E402
