"""Tests must not inherit model or scanner settings from backend/.env.

Without this a test can drive a running ZAP against a real address.
"""

import pytest

from app.shared.db import connect

_SETTINGS = (
    "LLM_MODE", "GEMINI_API_KEY", "GEMINI_MODEL", "OPENROUTER_API_KEY",
    "OPENROUTER_MODEL", "QWEN_BASE_URL", "QWEN_MODEL", "LLM_FALLBACK_ORDER",
    "LLM_CACHE_DIR",
    "ZAP_BASE_URL", "ZAP_API_KEY",
)


@pytest.fixture(autouse=True)
def _clean_outside_settings(monkeypatch, tmp_path):
    for name in _SETTINGS:
        monkeypatch.delenv(name, raising=False)
    # No test may start a real scanner container by accident.
    monkeypatch.setenv("WARRANT_DOCKER", "docker-disabled-in-tests")
    # No test may write into the real database. Tests that set DB_PATH still win.
    db = tmp_path / "warrant-test.db"
    connect(db).close()
    monkeypatch.setenv("DB_PATH", str(db))
