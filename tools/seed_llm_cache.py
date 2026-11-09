"""Seed the LLM REPLAY cache with one planner response.

Run this once before executing a REPLAY run so the planner has a cache hit.
Usage:
    python tools/seed_llm_cache.py

The script writes one entry to fixtures/llm_cache (or $LLM_CACHE_DIR).
It does NOT call a live LLM. All data is crafted by the project team.
"""

import json
import os
import sys
from pathlib import Path

# Allow importing backend app modules from this script.
_REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO / "backend"))

from app.features.gateway.service import action_hash
from app.features.llm.cache import DiskResponseCache, make_cache_key
from app.features.planner.prompt import SYSTEM_PROMPT, build_user_prompt
from app.features.planner.schemas import PlannerInput
from app.features.llm.router import DEFAULT_GEMINI_MODEL

# --- Sample RunState used to produce the cache key. Mirrors a minimal first step. ---
SAMPLE_INPUT = PlannerInput(
    scope={"targets": ["192.168.1.1/32"], "exclusions": [], "assetImpact": {}},
    allowedTools=["nmap"],
    profiles={"nmap": ["nmapDiscovery", "nmapServiceDetect"]},
    inventory=[],
    history=[],
    findings=[],
    budgets={"llmCallsLeft": 40, "iterationsLeft": 12},
)

# --- Sample Proposal. Crafted by the project team. Marked as REPLAY in every run. ---
SAMPLE_PROPOSAL = {
    "decision": "runTool",
    "tool": "nmap",
    "target": "192.168.1.1",
    "profile": "nmapDiscovery",
    "parameters": {},
    "rationale": (
        "No prior scans exist. An Nmap discovery scan against the single in-scope host "
        "establishes open TCP ports and running services. This is the mandatory first step."
    ),
    "basedOn": [],
    "expectedEvidence": "Open TCP port list and service version banner for 192.168.1.1.",
    "stopReason": None,
}

SAMPLE_STOP_PROPOSAL = {
    "decision": "stop",
    "tool": None,
    "target": None,
    "profile": None,
    "parameters": {},
    "rationale": (
        "All in-scope hosts scanned. No further allowed tools or unexplored targets remain."
    ),
    "basedOn": [],
    "expectedEvidence": None,
    "stopReason": "scanComplete",
}


def main() -> None:
    cache_dir = os.environ.get(
        "LLM_CACHE_DIR",
        str(_REPO / "fixtures" / "llm_cache"),
    )
    cache = DiskResponseCache(cache_dir)

    user_prompt = build_user_prompt(SAMPLE_INPUT)
    key = make_cache_key(
        role="planner",
        model=DEFAULT_GEMINI_MODEL,
        system_prompt=SYSTEM_PROMPT,
        user_input=user_prompt,
    )
    cache.set(key, SAMPLE_PROPOSAL)
    print(f"[seed] wrote planner/runTool entry  cache_dir={cache_dir}  key={key[:16]}...")

    # Seed the state produced by the bundled Nmap discovery fixture.
    post_scan_input = PlannerInput(
        scope=SAMPLE_INPUT.scope,
        allowedTools=SAMPLE_INPUT.allowedTools,
        profiles=SAMPLE_INPUT.profiles,
        inventory=[{"id": "F-0001", "host": "192.168.1.1", "port": 80, "service": "tcp"}],
        history=[{
            "id": "A-0001", "tool": "nmap", "target": "192.168.1.1",
            "profile": "nmapDiscovery", "status": "done",
            "actionHash": action_hash("nmap", "192.168.1.1", "nmapDiscovery", {}),
        }],
        findings=[{
            "id": "F-0001", "title": "Open port 80/tcp on 192.168.1.1",
            "severity": "info", "asset": {"host": "192.168.1.1", "port": 80},
            "service": "tcp", "status": "suspected",
        }],
        budgets={"llmCallsLeft": 39, "iterationsLeft": 12},
    )
    user_prompt2 = build_user_prompt(post_scan_input)
    key2 = make_cache_key(
        role="planner",
        model=DEFAULT_GEMINI_MODEL,
        system_prompt=SYSTEM_PROMPT,
        user_input=user_prompt2,
    )
    cache.set(key2, SAMPLE_STOP_PROPOSAL)
    print(f"[seed] wrote planner/stop entry      cache_dir={cache_dir}  key={key2[:16]}...")
    print("[seed] done. LLM_MODE=REPLAY runs will now hit these entries.")


if __name__ == "__main__":
    main()

