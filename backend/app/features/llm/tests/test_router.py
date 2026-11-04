"""Tests for ModelRouter. Docs reference: docs/04 section 5 and docs/12 step B1."""

from unittest.mock import patch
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
