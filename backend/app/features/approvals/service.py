"""Held action queue and the human only decision path, docs/12 step 2.5.

Design, per docs/06 section 5 and docs/07 section 3:
- The token is generated once per queue instance, held in memory, returned to
  the caller for terminal printing. It is never stored in the database.
- decide() is the only write to decisions. The FastAPI human router will call
  it; planner, router and adapter code never get the token and never call it.
- An approval authorizes exactly one action hash. authorization_for() is the
  check the run loop performs right before executing an action.
- Limits stated plainly: same machine, same process. This is code path and
  token separation, not an operating system boundary.
"""

import secrets
import sqlite3

from app.features.audit.api import record_entry
from app.shared.clock import utc_now_string
from app.shared.ids import make_id


class ApprovalQueue:
    def __init__(self, conn: sqlite3.Connection):
        self._conn = conn
        self._token: str = None

    def issue_token(self) -> str:
        """Generate the human token once. Callers print it to the terminal."""
        if self._token is None:
            self._token = secrets.token_urlsafe(32)
        return self._token

    def token(self) -> str:
        if self._token is None:
            raise RuntimeError("token not issued; call issue_token at startup")
        return self._token

    def create_held(
        self, *, runId: str, actionId: str, tool: str, target: str,
        profile: str, actionHash: str,
    ) -> dict:
        approval_id = self._next_id()
        now = utc_now_string()
        self._conn.execute(
            "INSERT INTO approvals (approvalId, runId, actionId, tool, target, "
            "profile, actionHash, decision, approver, reason, requestedAt, decidedAt) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, NULL, NULL, NULL, ?, NULL)",
            (approval_id, runId, actionId, tool, target, profile, actionHash, now),
        )
        self._conn.commit()
        record_entry(
            self._conn, actor="gateway", event="approvalRequested",
            payload={"approvalId": approval_id, "tool": tool, "profile": profile,
                     "target": target, "actionHash": actionHash},
        )
        return self._row(approval_id)

    def _next_id(self) -> str:
        row = self._conn.execute("SELECT COUNT(*) AS n FROM approvals").fetchone()
        return make_id("V", row["n"] + 1)

    def _row(self, approval_id: str) -> dict:
        row = self._conn.execute(
            "SELECT * FROM approvals WHERE approvalId = ?", (approval_id,)
        ).fetchone()
        if not row:
            raise LookupError(f"no approval {approval_id}")
        return dict(row)

    def _all_rows(self) -> list:
        rows = self._conn.execute("SELECT * FROM approvals").fetchall()
        return [dict(r) for r in rows]

    def decide(self, approval_id: str, *, token: str, decision: str, reason: str) -> dict:
        if token != self.token():
            raise PermissionError("unauthorized: human token required")
        if decision not in ("approve", "reject"):
            raise ValueError("decision must be approve or reject")
        record = self._row(approval_id)
        if record["decision"] is not None:
            raise ValueError("already decided")
        store = "approved" if decision == "approve" else "rejected"
        self._conn.execute(
            "UPDATE approvals SET decision = ?, approver = 'human', reason = ?, "
            "decidedAt = ? WHERE approvalId = ?",
            (store, reason, utc_now_string(), approval_id),
        )
        self._conn.commit()
        record_entry(
            self._conn, actor="human", event="approvalDecided",
            payload={"approvalId": approval_id, "decision": store,
                     "reason": reason, "actionHash": record["actionHash"]},
        )
        return {"approvalId": approval_id, "decision": store, "actor": "human",
                "reason": reason, "actionHash": record["actionHash"]}

    def authorization_for(self, approval_id: str, actionHash: str):
        """The grant the run loop needs before executing one held action.

        Returns the approval record only when that exact action was approved
        by the human. Anything else, wrong hash, rejected, undecided, none.
        """
        row = self._conn.execute(
            "SELECT * FROM approvals WHERE approvalId = ? AND actionHash = ?",
            (approval_id, actionHash),
        ).fetchone()
        if not row:
            return None
        if row["decision"] != "approved" or row["approver"] != "human":
            return None
        return dict(row)

    def pending(self) -> list:
        rows = self._conn.execute(
            "SELECT * FROM approvals WHERE decision IS NULL AND runId NOT IN "
            "(SELECT runId FROM runs WHERE status = 'stopped') ORDER BY requestedAt"
        ).fetchall()
        return [dict(r) for r in rows]

    def iter_audit_events(self):
        for row in self._conn.execute(
            "SELECT event FROM auditEntries ORDER BY seq"
        ).fetchall():
            yield row
        return
