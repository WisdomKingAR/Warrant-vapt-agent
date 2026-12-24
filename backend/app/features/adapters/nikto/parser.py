"""Nikto JSON output parser, docs/12 step A3.

Converts Nikto JSON output into finding-shaped dicts matching FindingIn from features/findings/schemas.py.

Nikto 2.5 writes one object per host with a "vulnerabilities" list. Hits of the
same rule are merged into one finding, because a single page app answers 200 to
every guessed file name. The flat list shape is the recorded demo fixture.

Nikto has no per-finding severity, so all findings default to info per docs/05 section 3.
Excerpt is the description field (verbatim from nikto output) so evidence rule 1 can match.

Fallback: if the top-level JSON parse fails, the parser reads text lines matching
'+ <message>' and converts each to one finding. Text-only mode is labelled IMPORT.
"""

import json
import re
from typing import Any, Callable, Dict, List, Optional

from app.shared.targets import parse_target, web_url


def parse_nikto_output(
    raw_content: str,
    run_id: str,
    raw_ref: str,
    sha256: str,
    target_host: str = "",
    mode: str = "LIVE",
    catchall: Optional[Callable[[str], bool]] = None,
) -> List[Dict[str, Any]]:
    """Parse Nikto output (JSON preferred, text fallback) into finding dicts.

    Args:
        raw_content: Raw output from nikto (JSON string or text).
        run_id: The run this scan belongs to.
        raw_ref: Reference string pointing at the raw file.
        sha256: SHA-256 hex of the raw file content.
        target_host: The scanned host/URL (recorded in asset).
        mode: LIVE or REPLAY.
        catchall: says whether a path only returns the site's catch all page.

    Returns:
        List of finding dicts.
    """
    try:
        return _parse_json(raw_content, run_id, raw_ref, sha256, target_host, mode, catchall)
    except (json.JSONDecodeError, KeyError):
        return _parse_text_fallback(raw_content, run_id, raw_ref, sha256, target_host)


def _parse_json(raw: str, run_id: str, raw_ref: str, sha256: str,
                target_host: str, mode: str, catchall=None) -> List[Dict[str, Any]]:
    data = json.loads(raw)
    if not isinstance(data, list):
        raise KeyError("not a list")

    if data and isinstance(data[0], dict) and "vulnerabilities" in data[0]:
        return _parse_report(data, raw, run_id, raw_ref, sha256, target_host, mode, catchall)

    findings = []
    for item in data:
        if not isinstance(item, dict):
            continue
        description = item.get("description", "")
        url = item.get("url", "")
        excerpt = description or url or "nikto finding"
        host = parse_target(target_host).host if target_host else ""
        asset: Dict[str, Any] = {"host": host, "url": url or target_host}

        finding: Dict[str, Any] = {
            "runId": run_id,
            "title": _shorten(description),
            "description": description,
            "asset": asset,
            "sources": [{
                "tool": "nikto",
                "ruleId": item.get("id", item.get("OSVDB", "")),
                "mode": mode,
                "toolSeverity": "info",
            }],
            "severity": "info",  # Nikto does not report severity. Default per docs/05 s3.
            "observation": excerpt,
            "evidence": [{
                "tool": "nikto",
                "runId": run_id,
                "rawRef": raw_ref,
                "excerpt": excerpt,
                "capturedAt": "",
                "sha256": sha256,
            }],
            "cwe": [],
            "cve": [],
            "status": "suspected",
        }
        findings.append(finding)

    return findings


def _parse_report(data: list, raw: str, run_id: str, raw_ref: str, sha256: str,
                  target: str, mode: str, catchall=None) -> List[Dict[str, Any]]:
    findings = []
    base = web_url(target).rstrip("/") if target else ""
    scheme = parse_target(base).scheme if base else None
    for host in data:
        name = str(host.get("host", ""))
        port = int(host["port"]) if str(host.get("port", "")).isdigit() else None
        root = base or f"{scheme or 'http'}://{name}:{port}"
        rules: Dict[str, list] = {}
        for hit in host.get("vulnerabilities", []):
            rules.setdefault(str(hit.get("id", "")), []).append(hit)
        for rule, hits in rules.items():
            message = hits[0].get("msg", "") or f"Nikto rule {rule}"
            paths = list(dict.fromkeys(hit.get("url", "") for hit in hits))
            # "/" is the home page itself, so headers reported there are real.
            false = [p for p in paths if catchall and p not in ("", "/")
                     and "header" not in message.lower() and catchall(p)]
            real = [p for p in paths if p not in false]
            for group, rejected in ((real, False), (false, True)):
                if group:
                    finding = _merged(run_id, raw, raw_ref, sha256, name, port, root,
                                      rule, message, group, hits, mode)
                    if rejected:
                        finding["status"] = "rejected"
                        finding["rejectionReason"] = (
                            "The server has no such address, or answers it like a made up address, "
                            "so this was not shown to exist.")
                    findings.append(finding)
    return findings


def _merged(run_id, raw, raw_ref, sha256, name, port, root, rule, message, paths, hits, mode):
    """One finding for one rule, naming the paths it was seen on."""
    first = paths[0]
    title = _shorten(message if first in ("", "/") or first in message else f"{first}: {message}")
    description = message
    if len(paths) > 1:
        title = f"{_shorten(message, 90)} ({len(paths)} paths)"
        description = f"{message} Paths: {', '.join(paths[:10])}"
        if len(paths) > 10:
            description += f" and {len(paths) - 10} more"
    quotes = [message]
    method = next((hit.get("method") for hit in hits if hit.get("url") == first), None)
    located = f'"method":"{method}","url":"{first}"'
    if located in raw:  # quoted from the file as written
        quotes.append(located)
    return {
        "runId": run_id,
        "title": title,
        "description": description,
        "asset": {"host": name, "port": port, "url": root + first},
        "sources": [{"tool": "nikto", "ruleId": rule, "mode": mode, "toolSeverity": "info"}],
        "severity": "info",
        "observation": message,
        "evidence": [{"tool": "nikto", "runId": run_id, "rawRef": raw_ref,
                      "excerpt": quote, "capturedAt": "", "sha256": sha256} for quote in quotes],
        "cwe": [],
        "cve": [],
        "status": "suspected",
    }


def _parse_text_fallback(raw: str, run_id: str, raw_ref: str, sha256: str,
                         target_host: str) -> List[Dict[str, Any]]:
    """IMPORT: parse Nikto text output lines starting with '+'. No severity."""
    findings = []
    pattern = re.compile(r"^\+\s+(.+)$")
    for line in raw.splitlines():
        m = pattern.match(line.strip())
        if not m:
            continue
        message = m.group(1).strip()
        # Skip header lines that are not findings.
        if any(message.startswith(s) for s in ("Target IP:", "Target Hostname:", "Target Port:",
                                                "Start Time:", "End Time:", "Server:", "requests:")):
            continue
        excerpt = message
        finding: Dict[str, Any] = {
            "runId": run_id,
            "title": _shorten(message),
            "description": message,
            "asset": {"host": target_host},
            "sources": [{"tool": "nikto", "ruleId": "text-fallback", "mode": "IMPORT", "toolSeverity": "info"}],
            "severity": "info",
            "observation": excerpt,
            "evidence": [{"tool": "nikto", "runId": run_id, "rawRef": raw_ref,
                           "excerpt": excerpt, "capturedAt": "", "sha256": sha256}],
            "cwe": [],
            "cve": [],
            "status": "suspected",
        }
        findings.append(finding)

    return findings


def _shorten(text: str, max_len: int = 120) -> str:
    return text[:max_len] if len(text) > max_len else text

