"""Planner integration tests, docs/12 step B2.

Tests exercise the full plan_next_action path using a seeded REPLAY cache so
no real LLM call is made. Covers happy path, validation failures, budget, and
duplicate prevention.
"""

import json
import os
import sqlite3
import tempfile
from pathlib import Path

import pytest

from app.features.planner.schemas import PlannerInput, Proposal
from app.features.planner.service import plan_next_action, validate_proposal
from app.features.llm.cache import DiskResponseCache, make_cache_key
from app.shared.db import connect, create_tables


# ---- Helpers ---------------------------------------------------------------- #

GOOD_PROPOSAL = {
    "decision": "runTool",
    "tool": "nmap",
    "target": "192.168.1.1",
    "profile": "quick",
    "parameters": {},
    "rationale": "Perform initial port scan on in-scope host to discover open services.",
    "basedOn": [],
    "expectedEvidence": "List of open TCP ports on 192.168.1.1.",
    "stopReason": None,
}

STOP_PROPOSAL = {
    "decision": "stop",
    "tool": None,
    "target": None,
    "profile": None,
    "parameters": {},
    "rationale": "All in-scope hosts have been scanned. No further actions possible.",
    "basedOn": [],
    "expectedEvidence": None,
    "stopReason": "scanComplete",
}

PLANNER_INPUT = PlannerInput(
    scope={"targets": ["192.168.1.1"], "exclusions": []},
    allowedTools=["nmap"],
    profiles={"nmap": ["quick", "full"]},
    inventory=[],
    history=[],
    findings=[],
    budgets={"llmCallsLeft": 40},
)


def _make_db() -> sqlite3.Connection:
    conn = connect(":memory:")
    create_tables(conn)
    return conn


def _seed_cache(tmp_dir: str, planner_input: PlannerInput, response: dict) -> str:
    """Write a REPLAY cache entry so plan_next_action uses it without live call."""
    from app.features.planner.prompt import SYSTEM_PROMPT, build_user_prompt
    from app.features.llm.router import DEFAULT_GEMINI_MODEL
    from app.features.llm.redaction import redact_text

    user_prompt = build_user_prompt(planner_input)
    # Router redacts before hashing; seed must match exactly.
    sanitized = redact_text(user_prompt)
    key = make_cache_key(role="planner", model=DEFAULT_GEMINI_MODEL, system_prompt=SYSTEM_PROMPT, user_input=sanitized)
    cache = DiskResponseCache(tmp_dir)
    cache.set(key, response)
    return key


# ---- Tests ------------------------------------------------------------------ #


def test_validate_proposal_happy_path():
    """A well-formed runTool proposal passes validation with no exception."""
    proposal = Proposal.model_validate(GOOD_PROPOSAL)
    validate_proposal(proposal, PLANNER_INPUT)  # must not raise


def test_validate_proposal_rejects_unknown_tool():
    """Pydantic rejects a tool not in the Literal union at schema level."""
    from pydantic import ValidationError

    bad = dict(GOOD_PROPOSAL, tool="sqlmap")
    with pytest.raises(ValidationError):
        Proposal.model_validate(bad)


def test_validate_proposal_rejects_unknown_profile():
    bad = dict(GOOD_PROPOSAL, profile="stealth")
    proposal = Proposal.model_validate(bad)
    with pytest.raises(ValueError, match="not valid for tool"):
        validate_proposal(proposal, PLANNER_INPUT)


def test_validate_proposal_rejects_out_of_scope_target():
    bad = dict(GOOD_PROPOSAL, target="10.0.0.99")
    proposal = Proposal.model_validate(bad)
    with pytest.raises(ValueError, match="not in scope"):
        validate_proposal(proposal, PLANNER_INPUT)


def test_validate_stop_requires_reason():
    bad = dict(STOP_PROPOSAL, stopReason=None)
    proposal = Proposal.model_validate(bad)
    with pytest.raises(ValueError, match="stopReason"):
        validate_proposal(proposal, PLANNER_INPUT)


def test_validate_stop_happy_path():
    proposal = Proposal.model_validate(STOP_PROPOSAL)
    validate_proposal(proposal, PLANNER_INPUT)  # must not raise


def test_plan_next_action_uses_replay_cache(tmp_path):
    """plan_next_action returns a Proposal from the cache, no live LLM call."""
    import app.features.llm.api as llm_api
    cache_dir = str(tmp_path)
    os.environ["LLM_CACHE_DIR"] = cache_dir
    llm_api._DEFAULT_ROUTER = None  # force fresh router with new cache dir
    _seed_cache(cache_dir, PLANNER_INPUT, GOOD_PROPOSAL)
    conn = _make_db()
    try:
        proposal = plan_next_action(PLANNER_INPUT, run_id="R-001", conn=conn)
        assert proposal.decision == "runTool"
        assert proposal.tool == "nmap"
        # Confirm llmCalls row was written
        row = conn.execute("SELECT * FROM llmCalls WHERE runId = ?", ("R-001",)).fetchone()
        assert row is not None
        assert row["role"] == "planner"
    finally:
        conn.close()
        llm_api._DEFAULT_ROUTER = None
        del os.environ["LLM_CACHE_DIR"]


def test_plan_next_action_raises_on_cache_miss(tmp_path):
    """plan_next_action raises RuntimeError when cache is empty and mode is REPLAY."""
    import app.features.llm.api as llm_api
    os.environ["LLM_CACHE_DIR"] = str(tmp_path)
    os.environ["LLM_MODE"] = "REPLAY"
    llm_api._DEFAULT_ROUTER = None  # force fresh router with empty cache dir
    conn = _make_db()
    try:
        with pytest.raises(RuntimeError, match="cache miss"):
            plan_next_action(PLANNER_INPUT, run_id="R-002", conn=conn)
    finally:
        conn.close()
        llm_api._DEFAULT_ROUTER = None
        del os.environ["LLM_CACHE_DIR"]
        del os.environ["LLM_MODE"]


def test_duplicate_prevention():
    """Validation rejects an action already present in history as done."""
    history_entry = {
        "id": "A-001",
        "tool": "nmap",
        "target": "192.168.1.1",
        "profile": "quick",
        "status": "done",
    }
    inp_with_history = PlannerInput(
        scope=PLANNER_INPUT.scope,
        allowedTools=PLANNER_INPUT.allowedTools,
        profiles=PLANNER_INPUT.profiles,
        inventory=[],
        history=[history_entry],
        findings=[],
        budgets={"llmCallsLeft": 40},
    )
    proposal = Proposal.model_validate(GOOD_PROPOSAL)
    with pytest.raises(ValueError, match="already exists in history"):
        validate_proposal(proposal, inp_with_history)
