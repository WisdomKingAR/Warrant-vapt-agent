"""Disk backed response cache for LLM calls.

Docs reference: docs/04 section 5 and docs/12 step B1.
Keyed on deterministic SHA256 of role, model, system prompt and user input.
"""

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional

from app.shared.hashing import sha256_hex


def make_cache_key(role: str, model: str, system_prompt: str, user_input: str) -> str:
    """Compute the deterministic cache key for an LLM request."""
    prompt_hash = sha256_hex(system_prompt)
    input_hash = sha256_hex(user_input)
    seed = f"{role}:{model}:{prompt_hash}:{input_hash}"
    return sha256_hex(seed)


class DiskResponseCache:
    """Stores and retrieves recorded model responses on disk."""

    def __init__(self, cache_dir: Optional[Path] = None) -> None:
        if cache_dir is not None:
            self._dir = Path(cache_dir)
        else:
            env_dir = os.getenv("LLM_CACHE_DIR")
            if env_dir:
                self._dir = Path(env_dir)
            else:
                self._dir = Path(__file__).resolve().parents[4] / "fixtures" / "llm_cache"
        self._dir.mkdir(parents=True, exist_ok=True)

    @property
    def directory(self) -> Path:
        return self._dir

    def get(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """Retrieve cached response dict by key, or None if absent."""
        file_path = self._dir / f"{cache_key}.json"
        if not file_path.exists():
            return None
        try:
            return json.loads(file_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return None

    def set(self, cache_key: str, response: Dict[str, Any]) -> Path:
        """Store response dict on disk keyed by cache_key."""
        file_path = self._dir / f"{cache_key}.json"
        file_path.write_text(json.dumps(response, indent=2), encoding="utf-8")
        return file_path

