"""testssl.sh --jsonfile output: a flat list of checks, each with a severity."""

import json
import re
from typing import Any, Dict, List

from app.features.adapters.common import web_finding

_SEVERITY = {"LOW": "low", "MEDIUM": "medium", "HIGH": "high", "CRITICAL": "critical"}
_OBJECT = re.compile(r"\{[^{}]*\}")


def _ids(value: Any, kind: str) -> List[str]:
    return [v for v in str(value or "").split() if re.fullmatch(rf"{kind}-\d[\d-]*", v)]


def parse_testssl(raw: str, run_id: str, raw_ref: str, sha256: str, url: str) -> List[Dict[str, Any]]:
    json.loads(raw)  # a cut off file is an error, not an empty result
    findings = []
    for block in _OBJECT.findall(raw):  # quoted from the file as written
        check = json.loads(block)
        severity = _SEVERITY.get(check.get("severity"))  # OK, INFO and WARN are not problems
        if not severity:
            continue
        rule, text = str(check.get("id", "")), str(check.get("finding", ""))
        findings.append(web_finding(
            tool="testssl", rule_id=rule, title=f"TLS check {rule}: {text}", severity=severity,
            observation=f"{rule}: {text}", quotes=[block], run_id=run_id, raw_ref=raw_ref,
            sha256=sha256, url=url, cwe=_ids(check.get("cwe"), "CWE"), cve=_ids(check.get("cve"), "CVE")))
    return findings
