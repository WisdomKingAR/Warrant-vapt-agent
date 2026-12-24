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


def hosts_for(url: str) -> List[str]:
    """The Host headers a scanner may use for this address."""
    parsed = parse_target(url)
    names = ["localhost", "127.0.0.1"] if parsed.host in ("localhost", "127.0.0.1") else [parsed.host]
    return [f"{name}:{parsed.port or 80}" for name in names]


def _http_url(target: str) -> Optional[str]:
    """Only plain HTTP can be read. HTTPS and bare hosts are not recorded."""
    if not target or not has_service_part(target):
        return None
    url = web_url(target)
    return url if url.startswith("http://") else None


class TrafficCapture:
    def __init__(self, target: str, run_id: str, action_id: str) -> None:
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
        done = run_tool("capture", args, name=f"{self._name}-read", timeout=120, out_dir=self._dir)
        if done.returncode != 0:
            raise RuntimeError(done.stderr.decode(errors="replace")[-300:])
        return done.stdout.decode(errors="replace")

    def _read(self) -> None:
        wide = f"/out/{self._action_id}_all.pcapng"
        ours = " or ".join(f'http.host == "{host}"' for host in hosts_for(self._url))
        streams = sorted(set(self._tshark(["-r", wide, "-Y", ours, "-T", "fields",
                                           "-e", "tcp.stream"]).split()), key=int)
        if not streams:
            return
        kept = f"{self._action_id}_traffic.pcapng"
        self._tshark(["-r", wide, "-Y", "tcp.stream in {" + ",".join(streams) + "}",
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
        self._findings = found["findings"]

    def add_to(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """The step's result with what the recording showed added to it."""
        return {**result, "findings": list(result.get("findings") or []) + self._findings}
