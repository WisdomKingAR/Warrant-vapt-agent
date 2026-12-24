"""Record what a scanner sends to the target while one step runs.

The capture container sees all traffic in Docker's machine, so the file is
narrowed to the connections addressed to this target and the wide one is
deleted. Recording is extra: if it fails, the scan step is unaffected.
"""

import logging
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.features.adapters.capture.rules import analyze
from app.shared.clock import utc_now_string
from app.shared.dockertool import docker_ready, finish_tool, run_tool, start_tool
from app.shared.hashing import sha256_hex
from app.shared.targets import has_service_part, parse_target, web_url

logger = logging.getLogger("warrant.capture")

FIELDS = ["tcp.stream", "http.host", "http.request.method", "http.request.uri",
          "http.authorization", "http.cookie", "http.file_data"]
_LONGEST_SECONDS = 1800
# An active scan sends a few hundred megabytes a minute, so recording has to stop somewhere.
_LARGEST_KB = 300_000


def hosts_for(url: str) -> List[str]:
    """The Host headers a scanner may use for this address."""
    parsed = parse_target(url)
    names = ["localhost", "127.0.0.1"] if parsed.host in ("localhost", "127.0.0.1") else [parsed.host]
    return [f"{name}:{parsed.port or 80}" for name in names]


def our_requests(url: str) -> str:
    """Display filter for requests to this address. Some scanners omit the port."""
    port = parse_target(url).port or 80
    named = [f'http.host == "{host}"' for host in hosts_for(url)]
    bare = [f'(http.host == "{host.rsplit(":", 1)[0]}" and tcp.dstport == {port})'
            for host in hosts_for(url)]
    return " or ".join(named + bare)


def conversations(rows: List[str]) -> str:
    """Display filter for every packet to or from the addresses those requests went to.

    Rows are "ip.dst, ipv6.dst, tcp.dstport". A list of stream numbers would be
    longer than Windows allows for a command after a large scan.
    """
    parts = set()
    for row in rows:
        ipv4, ipv6, port = (row.split("\t") + ["", "", ""])[:3]
        address = f"ip.addr == {ipv4}" if ipv4 else f"ipv6.addr == {ipv6}"
        if port and (ipv4 or ipv6):
            parts.add(f"({address} and tcp.port == {port})")
    return " or ".join(sorted(parts))


def _http_url(target: str) -> Optional[str]:
    """Only plain HTTP can be read. HTTPS and bare hosts are not recorded."""
    if not target or not has_service_part(target):
        return None
    url = web_url(target)
    return url if url.startswith("http://") else None


class TrafficCapture:
    def __init__(self, target: str, run_id: str, action_id: str, judge: bool = True) -> None:
        self.judge = judge  # False records the step without raising findings from it
        self._url = _http_url(target)
        self._run_id, self._action_id = run_id, action_id
        self._name = f"warrant-{run_id}-{action_id}-capture"
        self._dir = Path(os.getenv("RUN_OUTPUT_DIR", "/tmp/warrant_runs")) / run_id
        self._running = False
        self._findings: List[Dict[str, Any]] = []
        self.note: Optional[str] = None
        self.record: Optional[Dict[str, str]] = None

    def __enter__(self) -> "TrafficCapture":
        if self._url and docker_ready():
            try:
                self._dir.mkdir(parents=True, exist_ok=True)
                start_tool("capture", ["-i", "any", "-f", "tcp and not port 8090",
                                       "-a", f"duration:{_LONGEST_SECONDS}",
                                       "-a", f"filesize:{_LARGEST_KB}",
                                       "-w", f"/out/{self._action_id}_all.pcapng"],
                           name=self._name, out_dir=self._dir, ready="Capturing on")
                self._running = True
            except Exception as exc:  # the scan matters more than the recording
                self._failed(exc)
        return self

    def __exit__(self, *_exc) -> None:
        if not self._running:
            return
        try:
            finish_tool(self._name)
            self._read()
        except Exception as exc:
            self._failed(exc)
        finally:
            (self._dir / f"{self._action_id}_all.pcapng").unlink(missing_ok=True)

    def _failed(self, exc: Exception) -> None:
        logger.warning("traffic not recorded for %s: %s", self._action_id, exc)
        self.note = "The traffic of this step was not recorded."

    def _tshark(self, args: List[str]) -> str:
        done = run_tool("capture", args, name=f"{self._name}-read", timeout=600, out_dir=self._dir)
        if done.returncode != 0:
            raise RuntimeError(done.stderr.decode(errors="replace")[-300:])
        return done.stdout.decode(errors="replace")

    def _read(self) -> None:
        wide = f"/out/{self._action_id}_all.pcapng"
        if (self._dir / f"{self._action_id}_all.pcapng").stat().st_size >= _LARGEST_KB * 1000:
            self.note = f"Only the first {_LARGEST_KB // 1000} MB of traffic were recorded."
        ours = our_requests(self._url)
        ends = conversations(self._tshark(["-r", wide, "-Y", ours, "-T", "fields", "-e", "ip.dst",
                                           "-e", "ipv6.dst", "-e", "tcp.dstport"]).splitlines())
        if not ends:
            self.note = "The recording held no request to this target."
            return
        kept = f"{self._action_id}_traffic.pcapng"
        self._tshark(["-r", wide, "-Y", ends,
                      "-w", f"/out/{kept}"])
        rows = self._tshark(["-r", f"/out/{kept}", "-Y", f"http.request and ({ours})",
                             "-T", "fields", "-E", "occurrence=f",
                             *[part for field in FIELDS for part in ("-e", field)]]).splitlines()
        text_file = self._dir / f"{self._action_id}_traffic.txt"
        found = analyze(rows, self._url, self._run_id, f"{text_file}#capture")
        text_file.write_text(found["text"], encoding="utf-8", newline="\n")
        self.record = {"filePath": str(text_file), "sha256": sha256_hex(found["text"])}
        captured_at = utc_now_string()
        for finding in found["findings"]:
            for evidence in finding["evidence"]:
                evidence["capturedAt"] = captured_at
        self._findings = found["findings"] if self.judge else []

    def add_to(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """The step's result with what the recording showed added to it."""
        return {**result, "findings": list(result.get("findings") or []) + self._findings}
