"""Planner service and proposal validation.

Docs reference: docs/04 section 2 and docs/12 step B2.
Dependencies: depends on features.llm only per docs/12 section 2.
"""

import json
import ipaddress
import sqlite3
from typing import Any, Dict, List, Optional

from app.features.llm.api import call_llm
from app.features.planner.demo import demo_proposal
from app.features.planner.prompt import SYSTEM_PROMPT, build_user_prompt
from app.features.planner.schemas import PlannerInput, Proposal
from app.shared.targets import parse_target


def validate_proposal(proposal: Proposal, planner_input: PlannerInput) -> None:
    """Enforce the six deterministic planner rules from docs/04 section 2.2."""
    if proposal.decision in ("runTool", "act"):
        if not proposal.tool or proposal.tool == "none":
            raise ValueError("Proposal decision is runTool/act but tool is missing or none")
        if not proposal.target:
            raise ValueError("Proposal decision is runTool/act but target is missing")
        if not proposal.profile:
            raise ValueError("Proposal decision is runTool/act but profile is missing")

        if proposal.tool not in planner_input.allowedTools:
            raise ValueError(
                f"Proposed tool '{proposal.tool}' is not in allowedTools: {planner_input.allowedTools}"
            )

        valid_profiles = planner_input.profiles.get(proposal.tool, [])
        if proposal.profile not in valid_profiles:
            raise ValueError(
                f"Proposed profile '{proposal.profile}' is not valid for tool '{proposal.tool}'. "
                f"Allowed: {valid_profiles}"
            )

        # Check target against registered scope targets and known inventory
        scope_targets = planner_input.scope.get("targets", [])
        inventory_hosts = [item.get("host") for item in planner_input.inventory if item.get("host")]
        valid_targets = set(scope_targets + inventory_hosts)
        try:
            proposal_host = parse_target(proposal.target).host
        except ValueError:
            raise ValueError(f"Target '{proposal.target}' is not a valid host, IP or URL") from None
        valid_hosts = set(inventory_hosts)
        for entry in scope_targets:
            try:
                valid_hosts.add(parse_target(entry).host)
            except ValueError:
                continue
        in_registered_network = proposal_host in valid_hosts
        try:
            target_ip = ipaddress.ip_address(proposal_host)
            for entry in scope_targets:
                try:
                    if target_ip in ipaddress.ip_network(entry, strict=False):
                        in_registered_network = True
                        break
                except ValueError:
                    continue
        except ValueError:
            pass
        if valid_targets and proposal.target not in valid_targets and not in_registered_network:
            # Check prefix or substring if target is a URL based on known host
            if not any(proposal.target.startswith(vt) or vt in proposal.target for vt in valid_targets):
                raise ValueError(
                    f"Target '{proposal.target}' is not in scope targets or discovered inventory"
                )

        # Rule 5: basedOn references
        if planner_input.history:
            valid_ids = {
                item.get("id")
                for item in (planner_input.inventory + planner_input.findings)
                if item.get("id")
            }
            if valid_ids and not any(bid in valid_ids for bid in proposal.basedOn):
                raise ValueError(
                    f"basedOn {proposal.basedOn} must reference a known inventory or finding id"
                )

        # Rule 6: Duplicate prevention
        for hist in planner_input.history:
            if (
                hist.get("tool") == proposal.tool
                and hist.get("target") == proposal.target
                and hist.get("profile") == proposal.profile
                and hist.get("status") in ("done", "denied", "held")
            ):
                raise ValueError(
                    f"Action {proposal.tool}:{proposal.profile} on {proposal.target} "
                    f"already exists in history with status {hist.get('status')}"
                )

    elif proposal.decision == "stop":
        if not proposal.stopReason:
            raise ValueError("Proposal decision is stop but stopReason is missing")


def plan_next_action(
    planner_input: PlannerInput,
    run_id: Optional[str] = None,
    conn: Optional[sqlite3.Connection] = None,
    mode: Optional[str] = None,
) -> Proposal:
    """Ask planner LLM for the next action and validate it.

    Docs/04 section 2.2 rule 1: one retry with the validation error, then fail.
    """
    if mode == "REPLAY":
        scripted = demo_proposal(planner_input)
        if scripted is not None:
            validate_proposal(scripted, planner_input)
            return scripted

    user_prompt = build_user_prompt(planner_input)
    raw_dict, _ = call_llm(
        role="planner",
        system_prompt=SYSTEM_PROMPT,
        user_input=user_prompt,
        run_id=run_id,
        conn=conn,
        mode=mode,
    )

    try:
        proposal = Proposal.model_validate(raw_dict)
        validate_proposal(proposal, planner_input)
        return proposal
    except ValueError as first_error:
        retry_input = (
            user_prompt
            + "\n\nThe previous answer was invalid: "
            + str(first_error)[:1000]
            + "\nReturn one corrected JSON object for the same state. Use the key"
            " decision with one of runTool, act, importFile, stop and always include"
            " rationale. Do not add other top level keys."
        )

    raw_dict, _ = call_llm(
        role="planner",
        system_prompt=SYSTEM_PROMPT,
        user_input=retry_input,
        run_id=run_id,
        conn=conn,
        mode=mode,
    )

    try:
        proposal = Proposal.model_validate(raw_dict)
    except Exception as exc:
        raise ValueError(
            f"Planner output does not match Proposal schema after retry: {exc}"
        ) from exc

    validate_proposal(proposal, planner_input)
    return proposal



