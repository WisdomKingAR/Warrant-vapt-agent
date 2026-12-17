"""Tests must not inherit model settings or keys from backend/.env."""

import pytest

_SETTINGS = (
    "LLM_MODE", "GEMINI_API_KEY", "GEMINI_MODEL", "OPENROUTER_API_KEY",
    "OPENROUTER_MODEL", "QWEN_BASE_URL", "QWEN_MODEL", "LLM_FALLBACK_ORDER",
    "LLM_CACHE_DIR",
)


@pytest.fixture(autouse=True)
def _clean_model_settings(monkeypatch):
    for name in _SETTINGS:
        monkeypatch.delenv(name, raising=False)
