"""Public API for the nuclei adapter. Only this file may be imported by other features."""

from app.features.adapters.nuclei.runner import run_nuclei_scan as run_nuclei

__all__ = ["run_nuclei"]
