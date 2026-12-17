"""Tests for ModelRouter. Docs reference: docs/04 section 5 and docs/12 step B1."""

from unittest.mock import patch

import httpx
import pytest

from app.features.llm.cache import make_cache_key
from app.features.llm.router import ModelRouter
from app.shared.db import connect, create_tables


def test_router_replay_returns_cached_response_and_record(tmp_path):
    router = ModelRouter(cache_dir=tmp_path, budget=10)
    sys_prompt = "You are a planner."
    user_input = "Target: 192.168.1.1"
    key = make_cache_key("planner", "gemini-2.5-flash", sys_prompt, user_input)
    router.cache.set(key, {"decision": "act", "tool": "nmap", "_tokens": {"prompt": 10, "completion": 5}})

    result, record = router.call_json(
        role="planner",
        system_prompt=sys_prompt,
        user_input=user_input,
        model="gemini-2.5-flash",
    )

    assert result == {"decision": "act", "tool": "nmap"}
    assert record.label == "REPLAY"
    assert record.promptTokens == 10
    assert record.completionTokens == 5
    assert record.cacheKey == key


def test_router_records_to_database(tmp_path):
    db_path = tmp_path / "test.db"
    conn = connect(db_path)
    create_tables(conn)

    router = ModelRouter(cache_dir=tmp_path, budget=10)
    sys_prompt = "You are a reviewer."
    user_input = "Check finding"
    key = make_cache_key("antithesis", "openrouter/auto", sys_prompt, user_input)
    router.cache.set(key, {"verdict": "notRefuted"})

    _, record = router.call_json(
        role="antithesis",
        system_prompt=sys_prompt,
        user_input=user_input,
        run_id="R-TEST-1",
        conn=conn,
    )

    row = conn.execute("SELECT * FROM llmCalls WHERE llmCallId = ?", (record.llmCallId,)).fetchone()
    assert row is not None
    assert row["role"] == "antithesis"
    assert row["runId"] == "R-TEST-1"
    assert row["label"] == "REPLAY"


def test_router_maps_provider_error_without_key(tmp_path, monkeypatch):
    """A provider status becomes a clear RuntimeError, never the key URL."""
    monkeypatch.setenv("LLM_MODE", "LIVE")
    monkeypatch.setenv("GEMINI_API_KEY", "secret-key-value")
    router = ModelRouter(cache_dir=tmp_path, budget=10)
    request = httpx.Request("POST", "https://example.test/generateContent?key=secret-key-value")
    response = httpx.Response(503, request=request, json={"error": {"status": "UNAVAILABLE"}})

    def fail(*args, **kwargs):
        raise httpx.HTTPStatusError("provider failed", request=request, response=response)

    monkeypatch.setattr(router, "_call_gemini_api", fail)

    with pytest.raises(RuntimeError) as caught:
        router.call_json("planner", "Sys", "Input", model="gemini-2.5-flash")

    message = str(caught.value)
    assert "HTTP 503" in message
    assert "UNAVAILABLE" in message
    assert "secret-key-value" not in message


def test_router_maps_provider_timeout(tmp_path, monkeypatch):
    monkeypatch.setenv("LLM_MODE", "LIVE")
    monkeypatch.setenv("GEMINI_API_KEY", "secret-key-value")
    router = ModelRouter(cache_dir=tmp_path, budget=10)

    def slow(*args, **kwargs):
        raise httpx.ReadTimeout("slow provider")

    monkeypatch.setattr(router, "_call_gemini_api", slow)

    with pytest.raises(RuntimeError, match="timed out"):
        router.call_json("planner", "Sys", "Input", model="gemini-2.5-flash")


def test_router_commits_call_record(tmp_path):
    """The llmCalls row survives closing the connection, so accounts persist."""
    db_path = tmp_path / "commit.db"
    conn = connect(db_path)
    create_tables(conn)

    router = ModelRouter(cache_dir=tmp_path, budget=10)
    key = make_cache_key("planner", "gemini-2.5-flash", "Sys", "Input")
    router.cache.set(key, {"step": 1})

    _, record = router.call_json(
        "planner", "Sys", "Input", run_id="R-COMMIT", conn=conn
    )
    conn.close()

    reopened = connect(db_path)
    try:
        row = reopened.execute(
            "SELECT llmCallId FROM llmCalls WHERE llmCallId = ?", (record.llmCallId,)
        ).fetchone()
        assert row is not None
    finally:
        reopened.close()


def test_router_exhausts_budget(tmp_path):
    router = ModelRouter(cache_dir=tmp_path, budget=2)
    sys_prompt = "Sys"
    user_input = "In"
    key = make_cache_key("planner", "gemini-2.5-flash", sys_prompt, user_input)
    router.cache.set(key, {"step": 1})

    # Call 1 & 2 succeed
    router.call_json("planner", sys_prompt, user_input, run_id="R-BUDGET")
    router.call_json("planner", sys_prompt, user_input, run_id="R-BUDGET")

    # Call 3 exceeds budget
    with pytest.raises(RuntimeError, match="exhausted LLM call budget"):
        router.call_json("planner", sys_prompt, user_input, run_id="R-BUDGET")


def test_router_mock_live_call(tmp_path, monkeypatch):
    monkeypatch.setenv("LLM_MODE", "LIVE")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-1234")

    router = ModelRouter(cache_dir=tmp_path, budget=10)
    sys_prompt = "Planner prompt"
    user_input = "Input data"

    mock_response = ({"decision": "act", "tool": "zap"}, 50, 20)
    with patch.object(router, "_call_live", return_value=mock_response):
        result, record = router.call_json(
            role="planner",
            system_prompt=sys_prompt,
            user_input=user_input,
        )

    assert result == {"decision": "act", "tool": "zap"}
    assert record.label == "LIVE"
    assert record.promptTokens == 50
    assert record.completionTokens == 20

    # Live call must be written to cache for future replay
    cached = router.cache.get(record.cacheKey)
    assert cached == {"decision": "act", "tool": "zap"}


def test_call_ids_continue_after_a_restart(tmp_path):
    """A new router on a saved database must not reuse an existing id."""
    conn = connect(tmp_path / "test.db")
    create_tables(conn)
    key = make_cache_key("antithesis", "openrouter/auto", "s", "u")
    ids = []
    for _ in range(2):  # each router stands for one backend process
        router = ModelRouter(cache_dir=tmp_path, budget=10)
        router.cache.set(key, {"ok": True})
        _, record = router.call_json(role="antithesis", system_prompt="s", user_input="u", conn=conn)
        ids.append(record.llmCallId)

    assert ids == ["L-0001", "L-0002"]
