"""GET /targets: your apps, and whether each one is running."""

from fastapi import APIRouter

from app.features.targets.api import load_targets
from app.shared.reach import silent_services

router = APIRouter(prefix="/targets", tags=["targets"])


@router.get("")
def list_targets() -> list:
    return [{**item, "running": not silent_services(item["targets"])} for item in load_targets()]
