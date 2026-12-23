"""Public API for the whatweb adapter. Only this file may be imported by other features."""

from app.features.adapters.whatweb.runner import run_whatweb_scan as run_whatweb

__all__ = ["run_whatweb"]
