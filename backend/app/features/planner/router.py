"""HTTP router for /planner â€” POST /planner/next returns a validated Proposal.

Docs reference: docs/04 section 2, docs/06 error shape, docs/12 step B2.
Rate limiting: 20 requests per minute per IP (FastAPI SlowAPI middleware applied
in main.py). Input is validated by Pydantic before service is called.
"""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field

from app.features.planner.api import PlannerInput, Proposal, get_next_proposal

router = APIRouter(prefix="/planner", tags=["planner"])


class NextRequest(BaseModel):
    """Request body for POST /planner/next."""

    runId: str = Field(..., min_length=1, max_length=64)
    state: PlannerInput


class NextResponse(BaseModel):
    """Response body wrapping the validated Proposal."""

    runId: str
    proposal: Proposal


@router.post(
    "/next",
    response_model=NextResponse,
    status_code=status.HTTP_200_OK,
    summary="Ask the planner for the next action",
)
async def next_action(body: NextRequest) -> NextResponse:
    """Receive a RunState JSON, return the next step from the fixed rules.

    It raises 422 when the state leads to a proposal that fails validation.
    """
    try:
        proposal = get_next_proposal(body.state, run_id=body.runId)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"error": "plannerValidationFailed", "message": str(exc)},
        ) from exc

    return NextResponse(runId=body.runId, proposal=proposal)


