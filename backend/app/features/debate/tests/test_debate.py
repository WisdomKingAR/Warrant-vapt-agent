"""Tests for debate schemas and threshold logic. Docs/04 section 4.

These tests only cover deterministic logic (threshold, schema shape).
LLM calls are not invoked here.
"""

import pytest
from pydantic import ValidationError
from app.features.debate.schemas import DebateFinding, DebateResult, ThesisResult, AntithesisResult, FinalResult
from app.features.debate.service import _above_threshold


def _make_finding(severity: str) -> DebateFinding:
    return DebateFinding(
        findingId="F-0001",
        title="Test finding",
        severity=severity,
        description="desc",
        assetHost="192.168.1.1",
        evidenceExcerpts=["excerpt"],
        evidenceIds=["EV-0001"],
    )


def test_above_threshold_critical():
    assert _above_threshold("critical") is True


def test_above_threshold_high():
    assert _above_threshold("high") is True


def test_above_threshold_medium():
    assert _above_threshold("medium") is False


def test_above_threshold_low():
    assert _above_threshold("low") is False


def test_above_threshold_info():
    assert _above_threshold("info") is False


def test_above_threshold_unknown_returns_false():
    assert _above_threshold("unknown") is False


def test_debate_finding_schema_valid():
    f = _make_finding("high")
    assert f.findingId == "F-0001"
    assert f.severity == "high"


def test_antithesis_note_max_400():
    # docs/04 section 4 caps the note at 400 characters, so the schema rejects
    # anything longer; the service truncates before construction.
    with pytest.raises(ValidationError):
        AntithesisResult(
            findingId="F-0001",
            verdict="inconclusive",
            checks={},
            note="x" * 500,
        )


def test_debate_result_mode_literal():
    thesis = ThesisResult(findingId="F-0001", claim="test", proposedSeverity="high")
    antithesis = AntithesisResult(findingId="F-0001", verdict="notRefuted", checks={}, note="")
    final = FinalResult(findingId="F-0001", status="suspected")
    result = DebateResult(
        findingId="F-0001",
        thesis=thesis,
        antithesis=antithesis,
        final=final,
        mode="REPLAY",
    )
    assert result.mode == "REPLAY"

