"""The scan order, as fixed rules. Same input gives the same plan.

1. Nmap service detection on each host in scope.
2. For each web service: WhatWeb, ZAP passive check, and testssl.sh on HTTPS.
3. Nikto, ZAP active scan, then Nuclei, on each web service. The gate holds both.

A typed URL or port names the web service and nothing else on that host is
widened to. A bare host gets web checks on the web ports Nmap found. Anything
already in the history, whatever its outcome, is not proposed again.
"""

import ipaddress
from typing import List, Optional, Tuple

from app.features.planner.schemas import PlannerInput, Proposal
from app.shared.targets import has_service_part, parse_target, web_url

WEB_PORTS = {80, 443, 3000, 3001, 8000, 8008, 8080, 8443, 8888}


def _single_host(entry: str) -> Optional[str]:
    """The target to scan for a scope entry, or None for a wider address range."""
    try:
        network = ipaddress.ip_network(entry, strict=False)
    except ValueError:
        return entry
    return str(network.network_address) if network.num_addresses == 1 else None


def _web_services(state: PlannerInput, hosts: List[str]) -> List[Tuple[str, str]]:
    """(url, id of the observation behind it) for every web service to check."""
    typed = [web_url(entry) for entry in hosts if has_service_part(entry)]
    services = [(url, "") for url in typed]
    named = {parse_target(url).host for url in typed}
    for item in state.inventory:
        host, port = item.get("host"), item.get("port")
        service = str(item.get("service") or "").lower()
        if not host or not port or host in named:
            continue
        if "http" not in service and port not in WEB_PORTS:
            continue
        secure = port in (443, 8443) or "https" in service or "ssl" in service
        literal = f"[{host}]" if ":" in host else host
        services.append((f"{'https' if secure else 'http'}://{literal}:{port}", item.get("id", "")))
    return services


def _steps(state: PlannerInput, hosts: List[str]):
    """Every step that applies, in order. (tool, profile, target, why, basedOn)."""
    for target in hosts:
        yield ("nmap", "nmapServiceDetect", target,
               f"Find the open ports and what answers on them at {target}.", "")
    services = _web_services(state, hosts)
    for url, seen in services:
        yield ("whatweb", "whatwebIdentify", url,
               f"Identify what {url} is built with.", seen)
        yield ("zap", "zapBaseline", url,
               f"{url} is a web service. Read its pages without sending attacks.", seen)
        if url.startswith("https"):
            yield ("testssl", "testsslCheck", url,
                   f"{url} uses HTTPS. Check its protocols and certificate.", seen)
    for url, seen in services:
        yield ("nikto", "niktoDefault", url,
               f"Check {url} for known files and server settings. It sends thousands of "
               "requests, so it needs your approval.", seen)
        yield ("zap", "zapActiveScan", url,
               f"The safe checks of {url} are done. An active scan sends test attacks, "
               "so it needs your approval.", seen)
        yield ("nuclei", "nucleiScan", url,
               f"Run known problem checks against {url}. They send probing requests, "
               "so they need your approval.", seen)


def list_steps(state: PlannerInput) -> List[Tuple[str, str, str]]:
    """(tool, profile, target) for every step this run will try, done or not."""
    hosts = [h for h in map(_single_host, state.scope.get("targets", [])) if h]
    return [(tool, profile, target) for tool, profile, target, _, _ in _steps(state, hosts)
            if tool in state.allowedTools]


def next_step(state: PlannerInput) -> Proposal:
    hosts = [h for h in map(_single_host, state.scope.get("targets", [])) if h]
    if not hosts:
        return Proposal(decision="stop", stopReason="noSingleHostTarget",
                        rationale="An address range cannot be scanned. Register single hosts or URLs.")
    done = {(item.get("tool"), item.get("profile"), item.get("target")) for item in state.history}
    known = [item["id"] for item in state.inventory + state.findings if item.get("id")]
    for tool, profile, target, why, seen in _steps(state, hosts):
        if tool not in state.allowedTools or (tool, profile, target) in done:
            continue
        based_on = [seen] if seen else known[:1]
        return Proposal(decision="runTool", tool=tool, profile=profile, target=target,
                        rationale=why[:600], basedOn=based_on)
    return Proposal(decision="stop", stopReason="scanComplete",
                    rationale="Every step that applies to this scope has been tried.")
