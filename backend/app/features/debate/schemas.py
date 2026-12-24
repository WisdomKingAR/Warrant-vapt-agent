"""Debate feature schemas, docs/04 section 4.

One round: thesis, antithesis, final.
Status: partial. LLM calls run in REPLAY. No live provider calls yet.
"""

from typing import Literal

from pydantic import BaseModel, Field


class DebateFinding(BaseModel):
    """Minimal finding slice passed to thesis and antithesis."""
    findingId: str
    title: str
    severity: str
    description: str = ""
    assetHost: str = ""
    assetUrl: str = ""
    observation: str = ""
    evidenceExcerpts: list[str] = Field(default_factory=list)
    evidenceIds: list[str] = Field(default_factory=list)


class ThesisResult(BaseModel):
    """Thesis agent output."""
    role: Literal["thesis"] = "thesis"
    findingId: str
    claim: str
    proposedSeverity: str
    evidenceIds: list[str] = Field(default_factory=list)
    note: str = ""


class AntithesisResult(BaseModel):
    """Antithesis agent output, docs/04 section 4 draft shape."""
    role: Literal["antithesis"] = "antithesis"
    findingId: str
    verdict: Literal["refuted", "notRefuted", "inconclusive"]
    checks: dict[str, bool] = Field(default_factory=dict)
    note: str = Field("", max_length=400)


class FinalResult(BaseModel):
    """Final agent output."""
    role: Literal["final"] = "final"
    findingId: str
    status: Literal["confirmed", "suspected"]
    uncertaintyNote: str = ""


class DebateResult(BaseModel):
    """Complete one-round debate result for a finding."""
    findingId: str
    thesis: ThesisResult
    antithesis: AntithesisResult
    final: FinalResult
    # Label required by AGENTS.md: every run result must state LIVE or REPLAY.
    mode: Literal["LIVE", "REPLAY"] = "REPLAY"
    sameModel: bool = False

