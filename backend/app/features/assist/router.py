"""HTTP for AI writing. Plain def routes, so a slow model does not stall other requests."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.features.assist.service import explain_finding, suggest_scan
from app.shared.db import get_conn

router = APIRouter(tags=["assist"])


class SentenceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sentence: str = Field(..., min_length=3, max_length=300)


def _unavailable(exc: Exception) -> HTTPException:
    return HTTPException(503, detail={"error": "modelUnavailable", "message": f"No model answer. {exc}"[:300]})


@router.post("/findings/{finding_id}/explain")
def post_explain(finding_id: str) -> dict:
    conn = get_conn()
    try:
        return explain_finding(conn, finding_id)
    except LookupError as exc:
        raise HTTPException(404, detail={"error": "findingNotFound", "findingId": finding_id}) from exc
    except (RuntimeError, ValueError) as exc:
        raise _unavailable(exc) from exc
    finally:
        conn.close()


@router.post("/assist/target")
def post_suggest(body: SentenceRequest) -> dict:
    try:
        return suggest_scan(body.sentence)
    except (RuntimeError, ValueError) as exc:
        raise _unavailable(exc) from exc
