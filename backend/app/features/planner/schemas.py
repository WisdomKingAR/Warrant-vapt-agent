"""Planner schemas and models.

Docs reference: docs/04 section 2.
"""

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field


class PlannerInput(BaseModel):
    """Structured RunState projection presented to the planner."""

    model_config = ConfigDict(populate_by_name=True)

    scope: Dict[str, Any] = Field(description="Scope definition with targets and exclusions")
    allowedTools: List[str] = Field(default_factory=list, description="Permitted scanner tools")
    profiles: Dict[str, List[str]] = Field(default_factory=dict, description="Profiles per tool")
    inventory: List[Dict[str, Any]] = Field(default_factory=list, description="Known discovered assets")
    history: List[Dict[str, Any]] = Field(default_factory=list, description="Actions already executed")
    findings: List[Dict[str, Any]] = Field(default_factory=list, description="Discovered findings")
    budgets: Dict[str, int] = Field(default_factory=dict, description="Remaining iteration/call counts")


class Proposal(BaseModel):
    """Next action proposed by the planning LLM."""

    model_config = ConfigDict(populate_by_name=True)

    decision: Literal["runTool", "act", "importFile", "stop"] = Field(
        description="The decision: run a tool, import an existing file, or stop"
    )
    tool: Optional[Literal["nmap", "zap", "nikto", "whatweb", "testssl", "nuclei", "none"]] = Field(
        default=None, description="Tool to run if decision is runTool or act"
    )
    target: Optional[str] = Field(
        default=None, description="Host, IP, or URL target for the tool"
    )
    profile: Optional[str] = Field(
        default=None, description="Named profile from the tool's allowed profiles"
    )
    parameters: Optional[Dict[str, Any]] = Field(
        default=None, description="Optional extra parameters"
    )
    rationale: str = Field(
        ..., max_length=600, description="Analyst rationale explaining the step"
    )
    basedOn: List[str] = Field(
        default_factory=list, description="IDs of inventory items or findings justifying action"
    )
    expectedEvidence: Optional[str] = Field(
        default=None, max_length=300, description="What evidence is expected from this action"
    )
    stopReason: Optional[str] = Field(
        default=None, description="Reason if decision is stop"
    )

