"""REPLAY mode loader for LLM responses.

Docs reference: docs/04 section 5 and AGENTS.md honesty rules.
In REPLAY mode every answer must come from a recording.
A cache miss in REPLAY raises RuntimeError immediately.
It never silently calls a live provider or invents an output.
"""

from typing import Any, Dict
from app.features.llm.cache import DiskResponseCache


def get_replay_response(cache: DiskResponseCache, cache_key: str) -> Dict[str, Any]:
    """Retrieve recorded response from cache or raise on miss.

    Args:
        cache: DiskResponseCache instance.
        cache_key: The deterministic SHA256 key.

    Returns:
        The cached JSON dictionary.

    Raises:
        RuntimeError: When no recording matches the cache key.
    """
    cached = cache.get(cache_key)
    if cached is None:
        raise RuntimeError(
            f"REPLAY cache miss for key {cache_key}. "
            "No recorded model response exists for this exact prompt and input."
        )
    return cached

