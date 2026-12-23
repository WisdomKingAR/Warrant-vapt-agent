"""Public API for the testssl adapter. Only this file may be imported by other features."""

from app.features.adapters.testssl.runner import run_testssl_scan as run_testssl

__all__ = ["run_testssl"]
