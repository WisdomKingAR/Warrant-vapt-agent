"""Model router for LLM calls.

Docs reference: docs/04 section 5 and docs/12 step B1.
Temperature zero always. Native JSON mode.
Per-run budget tracking. Recording to disk cache and llmCalls table.
"""

import json
import os
import sqlite3
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import httpx

from app.features.llm.cache import DiskResponseCache, make_cache_key
from app.features.llm.redaction import redact_text
from app.features.llm.replay import get_replay_response
from app.features.llm.schemas import LLMCallRecord
from app.shared.clock import utc_now_string
from app.shared.ids import make_id

DEFAULT_BUDGET = 40
DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"
DEFAULT_OPENROUTER_MODEL = "openrouter/auto"


class ModelRouter:
    """Routes LLM requests to REPLAY cache or live endpoints."""

    def __init__(
        self,
        cache_dir: Optional[Path] = None,
        budget: int = DEFAULT_BUDGET,
    ) -> None:
        self.cache = DiskResponseCache(cache_dir)
        self.budget = budget
        self._call_counts: Dict[str, int] = {}
        self._total_calls = 0

    def call_json(
        self,
        role: str,
        system_prompt: str,
        user_input: str,
        run_id: Optional[str] = None,
        model: Optional[str] = None,
        conn: Optional[sqlite3.Connection] = None,
    ) -> Tuple[Dict[str, Any], LLMCallRecord]:
        """Invoke LLM and return parsed JSON response with its call record."""
        run_key = run_id or "global"
        current_calls = self._call_counts.get(run_key, 0)
        if current_calls >= self.budget:
            raise RuntimeError(f"Run {run_key} exhausted LLM call budget of {self.budget}")

        chosen_model = model or self._select_model(role)
        sanitized_input = redact_text(user_input)
        cache_key = make_cache_key(role, chosen_model, system_prompt, sanitized_input)

        mode = os.getenv("LLM_MODE", "REPLAY").upper()
        gemini_key = os.getenv("GEMINI_API_KEY", "")
        openrouter_key = os.getenv("OPENROUTER_API_KEY", "")

        # If not explicitly LIVE or no API keys present, use REPLAY
        if mode != "LIVE" or (not gemini_key and not openrouter_key):
            result = get_replay_response(self.cache, cache_key)
            label = "REPLAY"
            prompt_tokens = result.get("_tokens", {}).get("prompt", 0)
            completion_tokens = result.get("_tokens", {}).get("completion", 0)
        else:
            result, prompt_tokens, completion_tokens = self._call_live(
                chosen_model, system_prompt, sanitized_input, gemini_key, openrouter_key
            )
            label = "LIVE"
            # Cache live response for future replay
            self.cache.set(cache_key, result)

        self._call_counts[run_key] = current_calls + 1
        self._total_calls += 1

        call_id = make_id("L", self._total_calls)
        record = LLMCallRecord(
            llmCallId=call_id,
            runId=run_id,
            role=role,
            model=chosen_model,
            cacheKey=cache_key,
            label=label,
            promptTokens=prompt_tokens,
            completionTokens=completion_tokens,
            timestamp=utc_now_string(),
        )

        if conn is not None:
            self._record_to_db(conn, record)

        # Remove internal token metadata if present before returning
        clean_result = {k: v for k, v in result.items() if not k.startswith("_")}
        return clean_result, record

    def _select_model(self, role: str) -> str:
        if role in ("planner", "thesis", "final"):
            return os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)
        return os.getenv("OPENROUTER_MODEL", DEFAULT_OPENROUTER_MODEL)

    def _call_live(
        self,
        model: str,
        system_prompt: str,
        user_input: str,
        gemini_key: str,
        openrouter_key: str,
    ) -> Tuple[Dict[str, Any], int, int]:
        """Call live provider via HTTP JSON API with temperature 0.

        Provider failures become RuntimeError so the planner route can return
        503 plannerUnavailable instead of a generic internal error. The request
        URL carries the API key, so it is never included in the message.
        """
        try:
            if gemini_key and "gemini" in model.lower():
                return self._call_gemini_api(model, system_prompt, user_input, gemini_key)
            if openrouter_key:
                return self._call_openrouter_api(model, system_prompt, user_input, openrouter_key)
        except httpx.HTTPStatusError as exc:
            provider_status = ""
            try:
                provider_status = exc.response.json().get("error", {}).get("status", "")
            except ValueError:
                pass
            suffix = f" {provider_status}" if provider_status else ""
            raise RuntimeError(
                f"Live model provider returned HTTP {exc.response.status_code}{suffix}"
            ) from None
        except httpx.TimeoutException:
            raise RuntimeError("Live model provider timed out") from None
        except (KeyError, IndexError, TypeError, ValueError):
            raise RuntimeError("Live model provider returned an unreadable response") from None
        raise RuntimeError("No suitable API key configured for live call")

    def _call_gemini_api(
        self, model: str, system_prompt: str, user_input: str, api_key: str
    ) -> Tuple[Dict[str, Any], int, int]:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            f"?key={api_key}"
        )
        payload = {
            "contents": [{"role": "user", "parts": [{"text": user_input}]}],
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "generationConfig": {"temperature": 0.0, "responseMimeType": "application/json"},
        }
        with httpx.Client(timeout=60.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()

        text = data["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(text)
        meta = data.get("usageMetadata", {})
        prompt_tokens = meta.get("promptTokenCount", 0)
        completion_tokens = meta.get("candidatesTokenCount", 0)
        return parsed, prompt_tokens, completion_tokens

    def _call_openrouter_api(
        self, model: str, system_prompt: str, user_input: str, api_key: str
    ) -> Tuple[Dict[str, Any], int, int]:
        url = "https://openrouter.ai/api/v1/chat/completions"
        headers = {"Authorization": f"Bearer {api_key}"}
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_input},
            ],
            "temperature": 0.0,
            "response_format": {"type": "json_object"},
        }
        with httpx.Client(timeout=60.0) as client:
            resp = client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        content = data["choices"][0]["message"]["content"]
        parsed = json.loads(content)
        usage = data.get("usage", {})
        return parsed, usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)

    def _record_to_db(self, conn: sqlite3.Connection, record: LLMCallRecord) -> None:
        """Insert one record into llmCalls table and commit it.

        The planner HTTP route closes its connection right after the call, so
        an uncommitted insert is rolled back and the token accounting is lost.
        """
        conn.execute(
            """
            INSERT INTO llmCalls (
                llmCallId, runId, role, model, cacheKey, label,
                promptTokens, completionTokens, timestamp
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record.llmCallId,
                record.runId,
                record.role,
                record.model,
                record.cacheKey,
                record.label,
                record.promptTokens,
                record.completionTokens,
                record.timestamp,
            ),
        )
        conn.commit()

