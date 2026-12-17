"""The scripted demo must not depend on a model, a prompt or a key."""

from app.features.planner.demo import demo_proposal
from app.features.planner.schemas import PlannerInput


def _state(history=(), target="192.168.1.1/32", tools=("nmap", "zap")):
    return PlannerInput(
        scope={"targets": [target], "exclusions": [], "assetImpact": {}},
        allowedTools=list(tools), profiles={}, inventory=[],
        history=list(history), findings=[],
        budgets={"llmCallsLeft": 40, "iterationsLeft": 12},
    )


def test_demo_walks_three_steps_then_stops():
    history, seen = [], []
    for _ in range(5):
        proposal = demo_proposal(_state(history))
        if proposal.decision == "stop":
            break
        seen.append(proposal.profile)
        history.append({"tool": proposal.tool, "profile": proposal.profile})
    assert seen == ["nmapDiscovery", "zapBaseline", "zapActiveScan"]
    assert proposal.stopReason == "scanComplete"


def test_demo_is_only_for_the_demo_scope():
    assert demo_proposal(_state(target="10.0.0.5/32")) is None


def test_demo_skips_tools_the_analyst_did_not_allow():
    assert demo_proposal(_state(tools=("zap",))).profile == "zapBaseline"
