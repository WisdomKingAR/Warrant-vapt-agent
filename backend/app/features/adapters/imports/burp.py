"""Burp Suite XML issue import parser."""

from urllib.parse import urlsplit

from app.features.adapters.imports.common import child_text, cves_from, finding, parse_root

_SEVERITY = {"critical": "critical", "high": "high", "medium": "medium",
             "low": "low", "information": "info", "info": "info"}


def parse_burp(raw: str, run_id: str, raw_ref: str, sha256: str) -> list[dict]:
    root = parse_root(raw)
    results = []
    for node in root.iter():
        if node.tag.rsplit("}", 1)[-1] != "issue":
            continue
        title = child_text(node, "name")
        host_node = next((item for item in node.iter()
                          if item.tag.rsplit("}", 1)[-1] == "host"), None)
        url = (host_node.text or "").strip() if host_node is not None else ""
        host = (host_node.attrib.get("ip", "") if host_node is not None else "")
        if not host:
            host = urlsplit(url).hostname or url
        if not host or not title:
            continue
        path = child_text(node, "path")
        url = f"{url.rstrip('/')}{path}" if url and path else url
        severity = _SEVERITY.get(child_text(node, "severity").lower(), "info")
        description = child_text(node, "issueDetail") or child_text(node, "background")
        results.append(finding(
            raw=raw, raw_ref=raw_ref, sha256=sha256, run_id=run_id,
            tool="burp", rule_id=child_text(node, "type") or title,
            title=title, description=description, host=host,
            severity=severity, url=url or None,
            cves=cves_from(" ".join(node.itertext())),
        ))
    return results
