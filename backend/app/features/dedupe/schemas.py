import hashlib
from typing import Any, Dict, List

CVE_PATTERN = r"^CVE-\d{4}-\d{4,}$"
CWE_PATTERN = r"^CWE-\d{1,5}$"


def make_dedupe_key(finding: Dict[str, Any]) -> str:
    """Build a dedupe key from normalized finding fields.

    Key components: title (normalized), cwe, asset host, port, protocol,
    url, parameter. This ensures that two findings from different tools
    reporting the same issue on the same asset merge, while different
    assets stay separate.
    """
    title = finding.get("title", "").lower().strip()
    cwe = finding.get("cwe", [])
    asset = finding.get("asset", {})
    host = asset.get("host", "").lower().strip()
    port = asset.get("port", "")
    protocol = asset.get("protocol", "").lower().strip()
    url = asset.get("url", "").lower().strip()
    parameter = asset.get("parameter", "").lower().strip()

    # Normalize cwe list to a canonical form
    cwe_sig = ",".join(sorted(str(c) for c in cwe if c))

    # Build the key components string
    components = "|".join([
        title,
        cwe_sig,
        host,
        str(port),
        protocol,
        url,
        parameter,
    ])

    return hashlib.sha256(components.encode("utf-8")).hexdigest()[:16]


def merge_findings(existing: Dict[str, Any], new_: Dict[str, Any]) -> Dict[str, Any]:
    """Merge a new finding into an existing one.

    Rules:
    - If the dedupe key matches, merge sources and evidence, keep the
      existing finding's asset and status (unless new_ overrides).
    - If dedupe keys differ, the findings are distinct; return new_ as-is.
    - Sources are deduplicated by (tool, ruleId) pair.
    - Evidence is appended from new_ if its sha256 is not already present.
    """
    existing_key = make_dedupe_key(existing)
    new_key = make_dedupe_key(new_)

    if existing_key != new_key:
        # Distinct findings - return the new one
        return new_

    # Same dedupe key: merge sources, keep evidence distinct
    merged = dict(existing)

    # Merge sources - deduplicate by (tool, ruleId)
    existing_sources = merged.get("sources", [])
    new_sources = new_.get("sources", [])

    existing_keys = {
        (s.get("tool", ""), s.get("ruleId", "")) for s in existing_sources
    }
    for s in new_sources:
        key = (s.get("tool", ""), s.get("ruleId", ""))
        if key not in existing_keys:
            existing_sources.append(s)
            existing_keys.add(key)

    merged["sources"] = existing_sources

    # Merge evidence - append if sha256 not already present
    existing_evidence = merged.get("evidence", [])
    new_evidence = new_.get("evidence", [])

    existing_shas = {e.get("sha256", "") for e in existing_evidence if e.get("sha256")}
    for e in new_evidence:
        if e.get("sha256", "") not in existing_shas:
            existing_evidence.append(e)

    merged["evidence"] = existing_evidence

    return merged