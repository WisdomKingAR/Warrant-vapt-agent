"""Tenable Nessus XML import parser."""

from app.features.adapters.imports.common import (
    child_text, cves_from, finding, parse_root, severity_from_score,
)


def parse_nessus(raw: str, run_id: str, raw_ref: str, sha256: str) -> list[dict]:
    root = parse_root(raw)
    results = []
    for host_node in root.iter():
        if host_node.tag.rsplit("}", 1)[-1] != "ReportHost":
            continue
        host = host_node.attrib.get("name", "")
        for node in host_node.iter():
            if node.tag.rsplit("}", 1)[-1] != "ReportItem":
                continue
            port_value = node.attrib.get("port", "")
            try:
                port = int(port_value)
            except ValueError:
                port = None
            title = node.attrib.get("pluginName", "Nessus finding")
            score = child_text(node, "cvss3_base_score") or child_text(node, "cvss_base_score")
            description = child_text(node, "description") or child_text(node, "synopsis")
            results.append(finding(
                raw=raw, raw_ref=raw_ref, sha256=sha256, run_id=run_id,
                tool="nessus", rule_id=node.attrib.get("pluginID", ""),
                title=title, description=description, host=host, port=port,
                severity=severity_from_score(score),
                cves=cves_from(" ".join(node.itertext())),
            ))
    return results
