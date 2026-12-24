"""The shared part of a scanner that writes one output file from its container."""

import os
import subprocess
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import httpx

from app.shared.clock import utc_now_string
from app.shared.dockertool import run_tool
from app.shared.hashing import sha256_hex
from app.shared.targets import has_service_part, parse_target, web_url


def reachable(url: str) -> bool:
    """True when anything answers at the address. Certificates are not judged here."""
    try:
        httpx.get(url, verify=False, timeout=15)
        return True
    except httpx.HTTPError:
        return False


def _failed(error: str, status: str = "failed") -> Dict[str, Any]:
    return {"status": status, "error": error, "rawFilePath": None, "sha256": None, "findings": []}


def run_file_tool(action: Dict[str, Any], *, service: str, suffix: str, timeout: int,
                  command: Callable[[str, str], List[str]],
                  parse: Callable[[str, str, str, str, str], List[Dict[str, Any]]],
                  answered: Optional[Callable[[str], bool]] = None,
                  clean: Callable[[str], str] = lambda raw: raw,
                  check_first: bool = False,
                  empty_ok: bool = False) -> Dict[str, Any]:
    """Run one tool, keep its output, parse it.

    command(url, out) builds the arguments. answered(raw) says whether the output
    shows the target replied, so silence is never reported as a clean result.
    check_first asks the target directly, for a tool whose silence is normal.
    empty_ok means the tool writes no file when it matches nothing.
    """
    if action.get("mode") == "REPLAY":
        return _failed(f"There is no recorded result for {service}. Use LIVE.")
    target, run_id, action_id = action.get("target", ""), action.get("runId", ""), action.get("actionId", "")
    try:
        url = web_url(target) if has_service_part(target) else f"http://{parse_target(target).host}"
    except ValueError as exc:
        return _failed(f"invalid target: {exc}")
    if check_first and not reachable(url):
        return _failed(f"{service} could not reach {url}")

    run_dir = Path(os.getenv("RUN_OUTPUT_DIR", "/tmp/warrant_runs")) / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    raw_file = run_dir / f"{action_id}_{service}.{suffix}"
    raw_file.unlink(missing_ok=True)

    timed_out = False
    try:
        proc = run_tool(service, command(url, f"/out/{raw_file.name}"), name=f"warrant-{run_id}-{action_id}",
                        timeout=timeout, out_dir=run_dir)
        if empty_ok and proc.returncode == 0 and not raw_file.exists():
            raw_file.write_text("", encoding="utf-8")
    except subprocess.TimeoutExpired:
        timed_out = True  # keep whatever was written before the limit
    except FileNotFoundError as exc:
        return _failed(str(exc))

    if not raw_file.exists():
        return _failed(f"{service} timed out after {timeout}s" if timed_out
                       else f"{service} produced no output",
                       "timedOut" if timed_out else "failed")
    raw = clean(raw_file.read_text(encoding="utf-8", errors="replace"))
    raw_file.write_text(raw, encoding="utf-8", newline="\n")
    if answered and not answered(raw):
        return _failed(f"{service} could not reach {url}")

    file_sha = sha256_hex(raw_file.read_text(encoding="utf-8"))
    try:
        findings = parse(raw, run_id, f"{raw_file}#{service}", file_sha, url)
    except ValueError as exc:
        return _failed(f"{service} output could not be read: {exc}")
    captured_at = utc_now_string()
    for finding in findings:
        for ev in finding["evidence"]:
            ev["capturedAt"] = captured_at
    return {"status": "timedOut" if timed_out else "done",
            "error": f"Stopped at the {timeout}s limit, results are partial" if timed_out else None,
            "rawFilePath": str(raw_file), "sha256": file_sha, "findings": findings, "mode": "LIVE"}


def web_finding(*, tool: str, rule_id: str, title: str, severity: str, observation: str,
                quotes: List[str], run_id: str, raw_ref: str, sha256: str, url: str,
                description: str = "", cwe: Optional[List[str]] = None,
                cve: Optional[List[str]] = None) -> Dict[str, Any]:
    """One finding about a web service, in the shape the findings feature stores."""
    target = parse_target(url)
    port = target.port or (443 if url.startswith("https") else 80)
    return {
        "runId": run_id, "title": title[:200], "description": description[:2000],
        "asset": {"host": target.host, "port": port, "protocol": "tcp", "url": url},
        "sources": [{"tool": tool, "ruleId": rule_id, "mode": "LIVE", "toolSeverity": severity}],
        "severity": severity, "observation": observation[:1000],
        "evidence": [{"tool": tool, "runId": run_id, "rawRef": raw_ref, "excerpt": q[:1000],
                      "capturedAt": "", "sha256": sha256} for q in quotes if q],
        "cwe": cwe or [], "cve": cve or [], "status": "suspected",
    }
