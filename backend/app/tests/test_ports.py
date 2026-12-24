"""Warrant keeps off ports 3000 and 8000, which the apps it scans often use."""

from app.main import ui_origins


def test_the_screen_is_allowed_on_its_default_port_only(monkeypatch):
    monkeypatch.delenv("WARRANT_UI_PORT", raising=False)
    assert ui_origins() == ["http://localhost:3100", "http://127.0.0.1:3100"]


def test_the_port_can_be_changed(monkeypatch):
    monkeypatch.setenv("WARRANT_UI_PORT", "4200")
    assert ui_origins() == ["http://localhost:4200", "http://127.0.0.1:4200"]
