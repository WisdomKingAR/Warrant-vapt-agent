"""Nmap XML parser, docs/12 step 3.2.

Parses Nmap XML output (defusedxml) into a list of finding-shaped dicts
matching FindingIn from features/findings/schemas.py. Only open ports are
kept. Nmap has no per-finding severity, so all findings default to info
and the analyst can override per docs/05 section 3 and docs/02 section 7.

Evidence excerpts are source snippets so the evidence checker can locate them
verbatim in the stored raw file.
"""

import re
from typing import Any, Dict, List

import defusedxml.ElementTree as ET


def parse_nmap_xml(xml_content: str, run_id: str, raw_ref: str, sha256: str,
                   mode: str = "LIVE") -> List[Dict[str, Any]]:
    """Parse Nmap XML string into a list of finding dicts.

    Args:
        xml_content: Full XML text from the Nmap output file.
        run_id: The run this scan belongs to.
        raw_ref: Reference string pointing at the raw file (path#section).
        sha256: SHA-256 hex of the raw file content for evidence integrity.

    Returns:
        List of finding dicts, one per open port per host.
    """
    try:
        root = ET.fromstring(xml_content)
    except ET.ParseError as exc:
        raise ValueError(f"malformed nmap XML: {exc}") from exc

    findings = []

    for host in root.findall("host"):
        status = host.find("status")
        if status is None or status.get("state") != "up":
            continue

        addr_el = host.find("address[@addrtype='ipv4']")
        if addr_el is None:
            continue
        host_addr = addr_el.get("addr", "")

        hostname_el = host.find("hostnames/hostname")
        hostname = hostname_el.get("name", "") if hostname_el is not None else ""
        # Report the name the analyst typed, so Nmap, ZAP and Nikto agree on the asset.
        typed = host.find("hostnames/hostname[@type='user']")
        shown = typed.get("name", "") if typed is not None else host_addr

        ports_el = host.find("ports")
        if ports_el is None:
            # Discovery scan: host is up but no port info. One finding for host discovery.
            findings.append(_host_up_finding(shown, hostname, run_id, raw_ref, sha256, mode,
                                             _raw_host_excerpt(xml_content, host_addr)))
            continue

        has_open = False
        for port in ports_el.findall("port"):
            state_el = port.find("state")
            if state_el is None or state_el.get("state") != "open":
                continue
            has_open = True
            port_num = int(port.get("portid", 0))
            protocol = port.get("protocol", "tcp")
            svc = port.find("service")
            service_name = svc.get("name", "unknown") if svc is not None else "unknown"
            product = svc.get("product", "") if svc is not None else ""
            version = svc.get("version", "") if svc is not None else ""
            # method="table" means Nmap only looked the port number up.
            if svc is not None and svc.get("method") == "table" and service_name != "unknown":
                answered_http = "HTTP/1" in svc.get("servicefp", "").replace("\\", "")
                service_name = "http" if answered_http else f"{service_name} (guessed from port number)"
            # Nmap names HTTPS as http inside an ssl tunnel.
            if svc is not None and svc.get("tunnel") == "ssl" and service_name == "http":
                service_name = "https"

            banner = _build_banner(host_addr, port_num, protocol, service_name, product, version)
            evidence_excerpt = _raw_port_excerpt(xml_content, host_addr, port_num) or banner
            finding = {
                "runId": run_id,
                "title": f"Open port {port_num}/{protocol} on {shown}",
                "description": (
                    f"Port {port_num}/{protocol} is open on {shown}. "
                    f"Service: {service_name} {product} {version}".strip()
                ),
                "asset": {
                    "host": shown,
                    "port": port_num,
                    "protocol": protocol,
                },
                "sources": [{
                    "tool": "nmap",
                    "ruleId": f"open-port-{port_num}",
                    "mode": mode,
                    "toolSeverity": "info",
                }],
                "severity": "info",
                "observation": banner,
                "evidence": [{
                    "tool": "nmap",
                    "runId": run_id,
                    "rawRef": raw_ref,
                    "excerpt": evidence_excerpt,
                    "capturedAt": "",   # filled by runner with utc_now_string()
                    "sha256": sha256,
                }],
                "cwe": [],
                "cve": [],
                "status": "suspected",
            }
            findings.append(finding)

        if not has_open:
            findings.append(_host_up_finding(shown, hostname, run_id, raw_ref, sha256, mode,
                                             _raw_host_excerpt(xml_content, host_addr)))

    return findings


def _build_banner(host: str, port: int, proto: str, svc: str, product: str, version: str) -> str:
    """Build a short deterministic banner string used as the evidence excerpt."""
    parts = [f"port {port}/{proto} open"]
    if svc and svc != "unknown":
        parts.append(f"service {svc}")
    if product:
        parts.append(product)
    if version:
        parts.append(version)
    return " ".join(parts)


def _raw_port_excerpt(xml_content: str, host: str, port_num: int) -> str:
    pattern = re.compile(
        rf"<port\b(?=[^>]*\bportid=['\"]{port_num}['\"])[^>]*>"
        rf".*?<state\b(?=[^>]*\bstate=['\"]open['\"])[^>]*/?>",
        re.DOTALL,
    )
    escaped = re.escape(host)
    for host_match in re.finditer(r"<host\b.*?</host>", xml_content, re.DOTALL):
        host_xml = host_match.group(0)
        if not re.search(rf"<address\b(?=[^>]*\baddr=['\"]{escaped}['\"])[^>]*/?>", host_xml):
            continue
        match = pattern.search(host_xml)
        if match:
            return match.group(0)[:1000]
    return ""


def _raw_host_excerpt(xml_content: str, host: str) -> str:
    escaped = re.escape(host)
    match = re.search(rf"<address\b(?=[^>]*\baddr=['\"]{escaped}['\"])[^>]*/?>", xml_content)
    return match.group(0)[:1000] if match else f"host {host} up"


def _host_up_finding(host: str, hostname: str, run_id: str, raw_ref: str, sha256: str,
                     mode: str = "LIVE", excerpt: str = "") -> Dict[str, Any]:
    label = hostname if hostname else host
    excerpt = excerpt or f"host {host} up"
    return {
        "runId": run_id,
        "title": f"Host up: {label}",
        "description": f"Host {host} responded to discovery scan.",
        "asset": {"host": host, "port": None, "protocol": None},
        "sources": [{"tool": "nmap", "ruleId": "host-up", "mode": mode, "toolSeverity": "info"}],
        "severity": "info",
        "observation": excerpt,
        "evidence": [{"tool": "nmap", "runId": run_id, "rawRef": raw_ref,
                       "excerpt": excerpt, "capturedAt": "", "sha256": sha256}],
        "cwe": [],
        "cve": [],
        "status": "suspected",
    }

