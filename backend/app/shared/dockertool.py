"""Run a scanner from lab/docker-compose.yml, one throwaway container per action.

The argument list is passed straight to Docker, never through a shell. Images are
pinned in the compose file only.
"""

import os
import shutil
import subprocess
import time
from pathlib import Path
from typing import List, Optional

_COMPOSE = Path(__file__).resolve().parents[3] / "lab" / "docker-compose.yml"


def _docker() -> Optional[str]:
    return shutil.which(os.environ.get("WARRANT_DOCKER", "docker"))


def docker_ready() -> bool:
    """True when the Docker engine answers."""
    docker = _docker()
    if not docker:
        return False
    try:
        return subprocess.run([docker, "version", "--format", "{{.Server.Version}}"],
                              capture_output=True, timeout=5).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def run_tool(service: str, args: List[str], *, name: str, timeout: int,
             out_dir: Optional[Path] = None) -> subprocess.CompletedProcess:
    """Run one compose service and wait. out_dir appears as /out in the container."""
    docker = _docker()
    if not docker:
        raise FileNotFoundError("Docker is not available. Start Docker Desktop.")
    command = [docker, "compose", "-f", str(_COMPOSE), "run", "--rm", "-T", "--name", name]
    if out_dir is not None:
        command += ["-v", f"{out_dir.resolve()}:/out"]
    try:
        return subprocess.run(command + [service] + args, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        # Killing the Docker client leaves the container scanning. Remove it.
        subprocess.run([docker, "rm", "-f", name], capture_output=True, timeout=60)
        raise


def start_tool(service: str, args: List[str], *, name: str, out_dir: Path, ready: str) -> None:
    """Start one compose service in the background and wait for it to log `ready`."""
    docker = _docker()
    if not docker:
        raise FileNotFoundError("Docker is not available. Start Docker Desktop.")
    subprocess.run([docker, "compose", "-f", str(_COMPOSE), "run", "-d", "-T", "--name", name,
                    "-v", f"{out_dir.resolve()}:/out", service] + args,
                   capture_output=True, timeout=120, check=True)
    for _ in range(100):
        logs = subprocess.run([docker, "logs", name], capture_output=True, timeout=30)
        if ready.encode() in logs.stdout + logs.stderr:
            return
        time.sleep(0.2)
    subprocess.run([docker, "rm", "-f", name], capture_output=True, timeout=60)
    raise RuntimeError(f"{service} did not start")


def finish_tool(name: str) -> None:
    """Ask a background tool to stop, so it can close its file, then remove it."""
    docker = _docker()
    if docker:
        subprocess.run([docker, "stop", "-t", "15", name], capture_output=True, timeout=60)
        subprocess.run([docker, "rm", "-f", name], capture_output=True, timeout=60)


def stop_containers(run_id: str) -> None:
    """Remove every scanner container of one run. run_tool names them warrant-RUN-ACTION."""
    docker = _docker()
    if not docker:
        return
    try:
        found = subprocess.run([docker, "ps", "-aq", "--filter", f"name=^warrant-{run_id}-"],
                               capture_output=True, timeout=30).stdout.decode().split()
        if found:
            subprocess.run([docker, "rm", "-f", *found], capture_output=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        pass  # the run is still marked stopped, and each tool keeps its own time limit
