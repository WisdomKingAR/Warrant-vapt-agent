"""Schemas for the LLM module.

Docs reference: docs/04 section 5 and docs/03.
Matches the llmCalls database table in shared/db.py.
"""

from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, Field


class LLMCallRecord(BaseModel):
    """Record of an LLM invocation stored in the database."""

    model_config = ConfigDict(populate_by_name=True)

    llmCallId: str = Field(description="Unique identifier L-XXXX")
    runId: Optional[str] = Field(default=None, description="Associated run id if any")
    role: str = Field(description="Planner, thesis, antithesis or final")
    model: str = Field(description="Model identifier string")
    cacheKey: Optional[str] = Field(default=None, description="SHA256 cache key")
    label: Literal["LIVE", "REPLAY"] = Field(description="Execution mode")
    promptTokens: Optional[int] = Field(default=None, description="Input token count")
    completionTokens: Optional[int] = Field(default=None, description="Output token count")
    timestamp: str = Field(description="UTC timestamp with Z suffix")

