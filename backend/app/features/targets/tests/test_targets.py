"""The "Your apps" list and the check that something answers before a live scan.

Every socket here is one this test opens itself on 127.0.0.1.
"""

import json
import socket
from contextlib import contextmanager

from fastapi.testclient import TestClient

from app.features.targets import api
from app.main import app
from app.shared.reach import answers, silent_services


@contextmanager
def listening():
    server = socket.socket()
    server.bind(("127.0.0.1", 0))
    server.listen()
    try:
        yield server.getsockname()[1]
    finally:
        server.close()


def closed_port() -> int:
    with listening() as port:
        pass
    return port


def test_answers_only_when_something_listens():
    with listening() as port:
        assert answers(f"http://localhost:{port}") is True
    assert answers(f"http://localhost:{closed_port()}") is False


def test_only_web_addresses_with_a_port_are_checked():
    dead = f"http://localhost:{closed_port()}"
    assert silent_services(["127.0.0.1", "10.0.0.0/24", dead]) == [dead]


def test_the_list_keeps_local_apps_only(tmp_path):
    def write(name, targets):
        (tmp_path / name).mkdir()
        (tmp_path / name / "target.json").write_text(json.dumps(
            {"name": name, "targets": targets, "tools": ["nmap"], "start": "x"}))

    write("mine", ["http://localhost:3000"])
    write("deployed", ["https://example.com:443"])
    assert [t["name"] for t in api.load_targets(tmp_path)] == ["mine"]


def test_both_of_the_shipped_apps_are_listed():
    names = [t["name"] for t in TestClient(app).get("/api/targets").json()]
    assert names == ["CivicFix", "Ekmat"]


def _scope(client, port):
    return client.post("/api/scope/", json={"targets": [f"http://localhost:{port}"],
                                            "allowedTools": ["nmap"]}).json()["scopeId"]


def test_a_live_scan_is_refused_when_nothing_answers():
    client = TestClient(app)
    scope_id = _scope(client, closed_port())
    reply = client.post("/api/runs/", json={"scopeId": scope_id, "request": "t", "mode": "LIVE"})
    assert reply.status_code == 409
    assert "Nothing answers" in reply.text


def test_a_live_scan_starts_when_the_app_answers():
    client = TestClient(app)
    with listening() as port:
        scope_id = _scope(client, port)
        reply = client.post("/api/runs/", json={"scopeId": scope_id, "request": "t", "mode": "LIVE"})
    assert reply.status_code == 201
