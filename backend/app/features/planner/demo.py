"""Scripted planner for the demo scope. No model, prompt or key is involved.

The answers are written by the project team (fixtures/demo/planner_steps.json)
and are only used for REPLAY runs on the demo target.
"""

import json
from pathlib import Path
from typing import Optional

from app.features.planner.schemas import PlannerInput, Proposal

DEMO_TARGETS = ["192.168.1.1/32"]
_STEPS = Path(__file__).resolve().parents[4] / "fixtures" / "demo" / "planner_steps.json"


def demo_proposal(state: PlannerInput) -> Optional[Proposal]:
    """Next scripted step, or None when this is not the demo scope."""
    if state.scope.get("targets") != DEMO_TARGETS:
        return None
    done = {(item["tool"], item["profile"]) for item in state.history}
    for step in json.loads(_STEPS.read_text(encoding="utf-8")):
        if step["tool"] in state.allowedTools and (step["tool"], step["profile"]) not in done:
            # Later steps must say which observation they build on.
            known = [item["id"] for item in state.findings + state.inventory if item.get("id")]
            return Proposal.model_validate({**step, "basedOn": known[:1]})
    return Proposal(decision="stop", stopReason="scanComplete",
                    rationale="Scripted demo. Every planned step has been handled.")
