"""Tests for REPLAY cache and miss behavior. Docs reference: docs/04 section 5."""

import pytest

from app.features.llm.cache import DiskResponseCache, make_cache_key
from app.features.llm.replay import get_replay_response


def test_make_cache_key_deterministic():
    k1 = make_cache_key("planner", "gemini-2.5-flash", "system prompt", "user input")
    k2 = make_cache_key("planner", "gemini-2.5-flash", "system prompt", "user input")
    assert k1 == k2
    assert len(k1) == 64


def test_make_cache_key_changes_on_input_or_prompt():
    k1 = make_cache_key("planner", "m1", "sys", "input1")
    k2 = make_cache_key("planner", "m1", "sys", "input2")
    k3 = make_cache_key("planner", "m1", "sys_other", "input1")
    assert k1 != k2
    assert k1 != k3


def test_cache_set_and_get(tmp_path):
    cache = DiskResponseCache(tmp_path)
    key = make_cache_key("planner", "m1", "sys", "input")
    data = {"decision": "act", "tool": "nmap"}

    assert cache.get(key) is None
    cache.set(key, data)
    retrieved = cache.get(key)
    assert retrieved == data


def test_replay_cache_miss_raises_runtime_error(tmp_path):
    cache = DiskResponseCache(tmp_path)
    missing_key = "0123456789abcdef" * 4

    with pytest.raises(RuntimeError, match="REPLAY cache miss"):
        get_replay_response(cache, missing_key)

