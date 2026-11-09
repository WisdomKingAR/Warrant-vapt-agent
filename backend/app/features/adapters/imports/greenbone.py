"""Greenbone and OpenVAS XML import parser."""

from app.features.adapters.imports.common import (
    child_text, cves_from, finding, parse_root, severity_from_score,
)


def parse_greenbone(raw: str, run_id: str, raw_ref: str, sha256: str) -> list[dict]:
    root = parse_root(raw)
    results = []
    for node in root.iter():
        if node.tag.rsplit("}", 1)[-1] != "result":
            continue
        host = child_text(node, "host")
        if not host:
            continue
        port_value = child_text(node, "port").split("/", 1)[0]
        try:
            port = int(port_value)
        except ValueError:
            port = None
        title = child_text(node, "name", "Greenbone finding")
        score = child_text(node, "severity")
        results.append(finding(
            raw=raw, raw_ref=raw_ref, sha256=sha256, run_id=run_id,
            tool="openvas", rule_id=child_text(node, "oid"), title=title,
            description=child_text(node, "description"), host=host,
            port=port, severity=severity_from_score(score),
            cves=cves_from(" ".join(node.itertext())),
        ))
    return results
