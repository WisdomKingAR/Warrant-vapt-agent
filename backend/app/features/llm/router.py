"""Model router for LLM calls.

Docs reference: docs/04 section 5 and docs/12 step B1.
Temperature zero always. Native JSON mode where the provider supports it.
Per-run budget tracking. Recording to disk cache and llmCalls table.

Live providers, tried in order until one answers (docs/04 section 5, fallback):
  1. gemini      GEMINI_API_KEY, GEMINI_MODEL
  2. openai      OPENAI_COMPATIBLE_BASE_URL, _MODEL, _API_KEY (any OpenAI compatible
                 server: Ollama, OpenRouter, DashScope, vLLM)
  3. openrouter  OPENROUTER_API_KEY, OPENROUTER_MODEL
Set LLM_FALLBACK_ORDER (for example "gemini,openai") to change the order.
"""

import json
import os
import re
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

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
DEFAULT_COMPATIBLE_MODEL = "qwen2.5:7b"  # an Ollama tag. Set OPENAI_COMPATIBLE_MODEL for others.

_GEMINI_ROLES = ("planner", "thesis", "final", "report", "explain", "chat")
_RETRYABLE_STATUS = {429, 503}  # busy: worth one more try
_THINK_BLOCK = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
_CODE_FENCE = re.compile(r"^```(?:json)?\s*(.*?)\s*```$", re.DOTALL | re.IGNORECASE)


def compatible_setting(name: str) -> str:
    """An OPENAI_COMPATIBLE_ setting. The older QWEN_ names are still read."""
    return (os.getenv(f"OPENAI_COMPATIBLE_{name}") or os.getenv(f"QWEN_{name}") or "").strip()


def extract_json(text: str) -> Dict[str, Any]:
    """Parse the JSON object in a model reply.

    Many models wrap JSON in a code fence or add a thinking block or a sentence
    around it. Strip those, then fall back to the outermost braces.
    """
    cleaned = _THINK_BLOCK.sub("", text or "").strip()
    fenced = _CODE_FENCE.match(cleaned)
    if fenced:
        cleaned = fenced.group(1).strip()
    try:
        parsed = json.loads(cleaned)
    except ValueError:
        start, end = cleaned.find("{"), cleaned.rfind("}")
        if start == -1 or end <= start:
            raise ValueError("no JSON object in model output") from None
        parsed = json.loads(cleaned[start:end + 1])
    if not isinstance(parsed, dict):
        raise ValueError("model output is not a JSON object")
    return parsed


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
        self._last_used: Optional[str] = None

    def call_json(
        self,
        role: str,
        system_prompt: str,
        user_input: str,
        run_id: Optional[str] = None,
        model: Optional[str] = None,
        conn: Optional[sqlite3.Connection] = None,
        mode: Optional[str] = None,
    ) -> Tuple[Dict[str, Any], LLMCallRecord]:
        """Invoke LLM and return parsed JSON response with its call record.

        mode is the run's own mode (LIVE or REPLAY). When given it decides
        whether the model is called live, so the UI choice and the model
        behaviour cannot disagree. Without it the LLM_MODE variable decides.
        """
        run_key = run_id or "global"
        current_calls = self._call_counts.get(run_key, 0)
        if current_calls >= self.budget:
            raise RuntimeError(f"Run {run_key} exhausted LLM call budget of {self.budget}")

        chosen_model = model or self._select_model(role)
        sanitized_input = redact_text(user_input)
        cache_key = make_cache_key(role, chosen_model, system_prompt, sanitized_input)

        requested = (mode or "").upper()
        effective_mode = requested if requested in ("LIVE", "REPLAY") else (
            os.getenv("LLM_MODE", "REPLAY").upper()
        )
        gemini_key = os.getenv("GEMINI_API_KEY", "")
        openrouter_key = os.getenv("OPENROUTER_API_KEY", "")
        has_live_provider = bool(gemini_key or openrouter_key or compatible_setting("BASE_URL"))

        used_model = chosen_model
        if effective_mode != "LIVE":
            result = get_replay_response(self.cache, cache_key)
            label = "REPLAY"
            prompt_tokens = result.get("_tokens", {}).get("prompt", 0)
            completion_tokens = result.get("_tokens", {}).get("completion", 0)
        elif not has_live_provider:
            # Used to fall back to REPLAY silently, which showed up as a confusing
            # cache miss. Say what is actually wrong.
            raise RuntimeError(
                "LIVE mode needs a model provider. Set GEMINI_API_KEY, OPENAI_COMPATIBLE_BASE_URL "
                "or OPENROUTER_API_KEY in backend/.env, or run in REPLAY mode."
            )
        else:
            self._last_used = None
            result, prompt_tokens, completion_tokens = self._call_live(
                chosen_model, system_prompt, sanitized_input, gemini_key, openrouter_key,
                role=role,
            )
            used_model = self._last_used or chosen_model
            label = "LIVE"
            # Cache live response for future replay
            self.cache.set(cache_key, result)

        self._call_counts[run_key] = current_calls + 1
        self._total_calls += 1

        call_id = make_id("L", self._next_call_number(conn))
        record = LLMCallRecord(
            llmCallId=call_id,
            runId=run_id,
            role=role,
            model=used_model,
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

    def _next_call_number(self, conn: Optional[sqlite3.Connection]) -> int:
        """Continue from the saved ids. The counter in memory restarts with the backend."""
        if conn is None:
            return self._total_calls
        row = conn.execute(
            "SELECT COALESCE(MAX(CAST(SUBSTR(llmCallId, 3) AS INTEGER)), 0) FROM llmCalls"
        ).fetchone()
        return row[0] + 1

    def _select_model(self, role: str) -> str:
        if role in _GEMINI_ROLES:
            return os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)
        return os.getenv("OPENROUTER_MODEL", DEFAULT_OPENROUTER_MODEL)

    # ---- live path with fallback ------------------------------------------- #

    def _provider_order(self, role: str) -> List[str]:
        configured = os.getenv("LLM_FALLBACK_ORDER", "")
        if configured.strip():
            names = [name.strip().lower() for name in configured.split(",") if name.strip()]
            return ["openai" if name == "qwen" else name for name in names]  # old name
        if role in _GEMINI_ROLES:
            return ["gemini", "openai", "openrouter"]
        return ["openrouter", "openai", "gemini"]  # keep a different family first

    def _model_for(self, provider: str, requested: str) -> str:
        if provider == "gemini":
            return requested if "gemini" in requested.lower() else os.getenv(
                "GEMINI_MODEL", DEFAULT_GEMINI_MODEL)
        if provider == "openai":
            return compatible_setting("MODEL") or DEFAULT_COMPATIBLE_MODEL
        return requested if "gemini" not in requested.lower() else os.getenv(
            "OPENROUTER_MODEL", DEFAULT_OPENROUTER_MODEL)

    def _call_live(
        self,
        model: str,
        system_prompt: str,
        user_input: str,
        gemini_key: str,
        openrouter_key: str,
        role: str = "planner",
    ) -> Tuple[Dict[str, Any], int, int]:
        """Call live providers in order until one answers, temperature 0.

        Provider failures become RuntimeError so the planner route can return
        503 plannerUnavailable instead of a generic internal error. Request URLs
        carry API keys, so they are never included in the message.
        """
        compatible_base = compatible_setting("BASE_URL")
        ready = {
            "gemini": bool(gemini_key),
            "openai": bool(compatible_base),
            "openrouter": bool(openrouter_key),
        }
        attempts: List[str] = []
        for provider in self._provider_order(role):
            if not ready.get(provider):
                continue
            used = self._model_for(provider, model)
            try:
                result = self._try_provider(
                    provider, used, system_prompt, user_input,
                    gemini_key, openrouter_key, compatible_base,
                )
                self._last_used = f"{provider}:{used}"
                return result
            except RuntimeError as exc:
                attempts.append(f"{provider}: {exc}")
        if not attempts:
            raise RuntimeError("No suitable API key configured for live call")
        if len(attempts) == 1:
            raise RuntimeError(attempts[0].split(": ", 1)[1])
        raise RuntimeError("All model providers failed. " + " | ".join(attempts))

    def _try_provider(
        self, provider: str, model: str, system_prompt: str, user_input: str,
        gemini_key: str, openrouter_key: str, compatible_base: str,
    ) -> Tuple[Dict[str, Any], int, int]:
        """One provider call. A 429 or 503 gets one retry after a short wait."""
        for attempt in range(2):
            try:
                if provider == "gemini":
                    return self._call_gemini_api(model, system_prompt, user_input, gemini_key)
                if provider == "openai":
                    return self._call_openai_api(
                        compatible_base, model, system_prompt, user_input,
                        compatible_setting("API_KEY"),
                    )
                return self._call_openrouter_api(model, system_prompt, user_input, openrouter_key)
            except httpx.HTTPStatusError as exc:
                status_code = exc.response.status_code
                if status_code in _RETRYABLE_STATUS and attempt == 0:
                    time.sleep(self._retry_delay(exc.response))
                    continue
                provider_status = ""
                try:
                    provider_status = exc.response.json().get("error", {}).get("status", "")
                except (ValueError, AttributeError):
                    pass
                suffix = f" {provider_status}" if provider_status else ""
                raise RuntimeError(
                    f"Live model provider returned HTTP {status_code}{suffix}"
                ) from None
            except httpx.TimeoutException:
                raise RuntimeError("Live model provider timed out") from None
            except httpx.TransportError:
                raise RuntimeError("Live model provider could not be reached") from None
            except (KeyError, IndexError, TypeError, ValueError):
                raise RuntimeError("Live model provider returned an unreadable response") from None
        raise RuntimeError("Live model provider is rate limited")  # pragma: no cover

    @staticmethod
    def _retry_delay(response: httpx.Response) -> float:
        try:
            wait = float(response.headers.get("retry-after", ""))
        except ValueError:
            wait = float(os.getenv("LLM_RETRY_DELAY", "2"))
        return max(0.0, min(wait, 10.0))

    def _call_gemini_api(
        self, model: str, system_prompt: str, user_input: str, api_key: str
    ) -> Tuple[Dict[str, Any], int, int]:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        )
        payload = {
            "contents": [{"role": "user", "parts": [{"text": user_input}]}],
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "generationConfig": {"temperature": 0.0, "responseMimeType": "application/json"},
        }
        # The key goes in a header, not the URL, so it cannot leak into logs.
        headers = {"x-goog-api-key": api_key}
        with httpx.Client(timeout=60.0) as client:
            resp = client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        text = data["candidates"][0]["content"]["parts"][0]["text"]
        parsed = extract_json(text)
        meta = data.get("usageMetadata", {})
        return parsed, meta.get("promptTokenCount", 0), meta.get("candidatesTokenCount", 0)

    def _call_openrouter_api(
        self, model: str, system_prompt: str, user_input: str, api_key: str
    ) -> Tuple[Dict[str, Any], int, int]:
        return self._call_openai_compatible(
            "https://openrouter.ai/api/v1", model, system_prompt, user_input, api_key
        )

    def _call_openai_api(
        self, base_url: str, model: str, system_prompt: str, user_input: str, api_key: str
    ) -> Tuple[Dict[str, Any], int, int]:
        return self._call_openai_compatible(base_url, model, system_prompt, user_input, api_key)

    def _call_openai_compatible(
        self, base_url: str, model: str, system_prompt: str, user_input: str, api_key: str
    ) -> Tuple[Dict[str, Any], int, int]:
        """POST {base_url}/chat/completions. Works for Ollama, OpenRouter, DashScope, vLLM."""
        url = base_url.rstrip("/") + "/chat/completions"
        headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
        payload: Dict[str, Any] = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_input},
            ],
            "temperature": 0.0,
            "response_format": {"type": "json_object"},
        }
        with httpx.Client(timeout=120.0) as client:
            resp = client.post(url, json=payload, headers=headers)
            if resp.status_code == 400:
                # Some servers reject response_format. Ask again without it and
                # rely on extract_json to find the object in the reply.
                payload.pop("response_format")
                resp = client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        content = data["choices"][0]["message"]["content"]
        parsed = extract_json(content)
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
