"""Planner: fixed rules pick the next step, then the proposal is validated.

Docs reference: docs/04 section 2.
"""

import ipaddress
import sqlite3
from typing import Optional

from app.features.planner.rules import next_step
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


def plan_next_action(planner_input: PlannerInput) -> Proposal:
    """The next step from the fixed rules, checked before it is returned."""
    proposal = next_step(planner_input)
    validate_proposal(proposal, planner_input)
    return proposal
