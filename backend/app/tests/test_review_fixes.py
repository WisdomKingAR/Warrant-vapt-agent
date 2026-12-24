"""Stop really stops, and the false file check cannot leave the scope."""

import subprocess

import httpx

from app.features.adapters.nikto import softfail
from app.features.adapters.zap import control
from app.features.runs.adapters import stop_scanners
from app.shared import dockertool


def test_stop_removes_this_runs_containers_only(monkeypatch):
    calls = []

    def run(command, **_kw):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0, b"abc\ndef\n" if "ps" in command else b"", b"")

    monkeypatch.setattr(dockertool, "_docker", lambda: "docker")
    monkeypatch.setattr(dockertool.subprocess, "run", run)
    dockertool.stop_containers("R-0001")
    assert "name=^warrant-R-0001-" in calls[0]
    assert calls[1] == ["docker", "rm", "-f", "abc", "def"]


def test_stop_tells_zap_to_stop_too(monkeypatch):
    asked = []
    monkeypatch.setenv("ZAP_BASE_URL", "http://zap")
    monkeypatch.setenv("ZAP_API_KEY", "k")
    monkeypatch.setattr(control.httpx, "get", lambda url, **_kw: asked.append(url))
    control.stop_zap()
    assert any("ascan/action/stopAllScans" in u for u in asked)
    assert any("spider/action/stopAllScans" in u for u in asked)


def test_stop_scanners_survives_a_missing_docker(monkeypatch):
    monkeypatch.setattr(dockertool, "_docker", lambda: None)
    monkeypatch.delenv("ZAP_BASE_URL", raising=False)
    stop_scanners("R-0001")


def test_the_file_check_never_requests_another_host(monkeypatch):
    urls = []

    class Client:
        def __init__(self, **_kw):
            pass

        def get(self, url):
            urls.append(url)
            return httpx.Response(200, content=b"home")

    monkeypatch.setattr(softfail.httpx, "Client", Client)
    check = softfail.catchall_check("http://localhost:3001")
    assert check("@evil.example/x") is False and check(".evil.example/x") is False
    assert len(urls) == 1
