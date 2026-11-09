"""Public API for the LLM module. Only this file may be imported by other features.

Docs reference: docs/12 step B1.
"""

import sqlite3
from typing import Any, Dict, Optional, Tuple

from app.features.llm.cache import make_cache_key
from app.features.llm.redaction import redact_text
from app.features.llm.router import ModelRouter
from app.features.llm.schemas import LLMCallRecord

_DEFAULT_ROUTER: Optional[ModelRouter] = None


def get_default_router() -> ModelRouter:
    """Return the singleton ModelRouter instance."""
    global _DEFAULT_ROUTER
    if _DEFAULT_ROUTER is None:
        _DEFAULT_ROUTER = ModelRouter()
    return _DEFAULT_ROUTER


def call_llm(
    role: str,
    system_prompt: str,
    user_input: str,
    run_id: Optional[str] = None,
    model: Optional[str] = None,
    conn: Optional[sqlite3.Connection] = None,
    mode: Optional[str] = None,
) -> Tuple[Dict[str, Any], LLMCallRecord]:
    """Invoke the model router for a structured JSON task.

    mode is the run mode (LIVE or REPLAY). It overrides the LLM_MODE variable.
    """
    router = get_default_router()
    return router.call_json(
        role=role,
        system_prompt=system_prompt,
        user_input=user_input,
        run_id=run_id,
        model=model,
        conn=conn,
        mode=mode,
    )


__all__ = [
    "LLMCallRecord",
    "call_llm",
    "get_default_router",
    "make_cache_key",
    "redact_text",
]



