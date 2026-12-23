"""Adapter registry for the run loop, docs/12 section 2 rule 7.

A new tool is a new adapter folder plus one line here. The planner names a
tool and profile only; this registry maps the tool to its fixed implementation.
"""

from typing import Callable, Dict

from app.features.adapters.nikto.api import TIMEOUT_SECONDS as NIKTO_LIMIT
from app.features.adapters.nikto.api import run_nikto
from app.features.adapters.nmap.api import TIMEOUT_SECONDS as NMAP_LIMIT
from app.features.adapters.nmap.api import run_nmap
from app.features.adapters.nuclei.api import TIMEOUT_SECONDS as NUCLEI_LIMIT
from app.features.adapters.nuclei.api import run_nuclei
from app.features.adapters.testssl.api import TIMEOUT_SECONDS as TESTSSL_LIMIT
from app.features.adapters.testssl.api import run_testssl
from app.features.adapters.whatweb.api import TIMEOUT_SECONDS as WHATWEB_LIMIT
from app.features.adapters.whatweb.api import run_whatweb
from app.features.adapters.zap.api import TIMEOUT_SECONDS as ZAP_LIMIT
from app.features.adapters.zap.api import run_zap, stop_zap
from app.shared.dockertool import stop_containers

ADAPTERS: Dict[str, Callable] = {
    "nmap": run_nmap,
    "zap": run_zap,
    "nikto": run_nikto,
    "whatweb": run_whatweb,
    "testssl": run_testssl,
    "nuclei": run_nuclei,
}

TIMEOUTS: Dict[str, int] = {
    "nikto": NIKTO_LIMIT,
    "nmap": NMAP_LIMIT,
    "nuclei": NUCLEI_LIMIT,
    "testssl": TESTSSL_LIMIT,
    "whatweb": WHATWEB_LIMIT,
    "zap": ZAP_LIMIT,
}


def stop_scanners(run_id: str) -> None:
    """End anything still scanning for this run."""
    stop_containers(run_id)
    stop_zap()
