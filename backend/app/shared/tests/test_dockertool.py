"""The one place that starts scanner containers. No real Docker is used here."""

import subprocess
from unittest.mock import patch

import pytest

from app.shared import dockertool


def _fake_docker(monkeypatch):
    monkeypatch.setenv("WARRANT_DOCKER", "docker")
    monkeypatch.setattr(dockertool.shutil, "which", lambda name: "docker")


def test_runs_the_compose_service_with_an_argument_list(monkeypatch, tmp_path):
    _fake_docker(monkeypatch)
    seen = []

    def fake_run(args, **kwargs):
        seen.append((args, kwargs))
        return subprocess.CompletedProcess(args, 0, b"out", b"")

    monkeypatch.setattr(dockertool.subprocess, "run", fake_run)
    dockertool.run_tool("nmap", ["-sV", "localhost"], name="warrant-A-1", timeout=30,
                        out_dir=tmp_path)

    args, kwargs = seen[0]
    assert args[:2] == ["docker", "compose"]
    assert args[-3:] == ["nmap", "-sV", "localhost"]
    assert "--rm" in args and "-T" in args
    assert args[args.index("--name") + 1] == "warrant-A-1"
    assert args[args.index("-v") + 1] == f"{tmp_path.resolve()}:/out"
    assert kwargs["timeout"] == 30 and not kwargs.get("shell")


def test_timeout_removes_the_container_so_no_scan_keeps_running(monkeypatch):
    _fake_docker(monkeypatch)
    seen = []

    def fake_run(args, **kwargs):
        seen.append(args)
        if "compose" in args:
            raise subprocess.TimeoutExpired(args, 1)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    monkeypatch.setattr(dockertool.subprocess, "run", fake_run)
    with pytest.raises(subprocess.TimeoutExpired):
        dockertool.run_tool("nikto", [], name="warrant-A-2", timeout=1)

    assert seen[-1] == ["docker", "rm", "-f", "warrant-A-2"]


def test_missing_docker_is_a_clear_error(monkeypatch):
    with patch.object(dockertool.shutil, "which", return_value=None):
        with pytest.raises(FileNotFoundError, match="Docker is not available"):
            dockertool.run_tool("nmap", [], name="warrant-A-3", timeout=1)


def test_a_target_that_looks_like_an_option_is_refused():
    from app.shared.targets import parse_target

    with pytest.raises(ValueError):
        parse_target("-iL")
