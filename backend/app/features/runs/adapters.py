"""Adapter registry for the run loop, docs/12 section 2 rule 7.

A new tool is a new adapter folder plus one line here. The planner names a
tool and profile only; this registry maps the tool to its fixed implementation.
"""

from typing import Callable, Dict

from app.features.adapters.nikto.api import run_nikto
from app.features.adapters.nmap.api import run_nmap
from app.features.adapters.zap.api import run_zap

ADAPTERS: Dict[str, Callable] = {
    "nmap": run_nmap,
    "zap": run_zap,
    "nikto": run_nikto,
}
