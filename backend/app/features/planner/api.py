"""Public planner API, docs/12 step B2.

Other features import only through this file, never service or schemas directly.
"""

import sqlite3
from typing import Any, Dict, Optional

from app.features.planner.rules import list_steps
from app.features.planner.schemas import PlannerInput, Proposal
from app.features.planner.service import plan_next_action

__all__ = ["PlannerInput", "Proposal", "get_next_proposal", "list_steps"]


def get_next_proposal(
    planner_input: PlannerInput,
    run_id: Optional[str] = None,
    conn: Optional[sqlite3.Connection] = None,
    mode: Optional[str] = None,
) -> Proposal:
    """The next action from the fixed rules. run_id, conn and mode are not needed.

    This is the only callable other features may use. All logic is in service.py.
    """
    return plan_next_action(planner_input)



