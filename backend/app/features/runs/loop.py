"""RunState schema and run loop, docs/12 step C1.

The loop is the single orchestrator. It calls planner, gate, adapters,
findings, evidence checker, dedupe, and risk in sequence per docs/02 sections
2 and 6. Nothing else may call adapters directly.
"""

import json
import sqlite3
from typing import Any, Callable, Dict, List, Optional

from app.features.audit.api import record_entry
from app.features.dedupe.schemas import make_dedupe_key, merge_findings
from app.features.evidence.service import check_finding
from app.features.findings.service import count_findings, get_finding, store_finding
from app.features.gateway.service import ActionGate
from app.features.scope.api import check_target
from app.features.approvals.service import ApprovalQueue
from app.features.planner.api import PlannerInput, get_next_proposal
from app.features.risk.schemas import compute_priority
from app.features.runs.service import EventSink, execute_action
from app.shared.clock import utc_now_string

MAX_ITERATIONS = 12
MAX_CONSECUTIVE_ERRORS = 3


def build_run_state(conn: sqlite3.Connection, run_id: str, scope_id: str) -> PlannerInput:
    """Assemble a PlannerInput from the current DB state of the run."""
    scope_row = conn.execute(
        "SELECT * FROM scopes WHERE scopeId = ?", (scope_id,)
    ).fetchone()
    scope = {
        "targets": json.loads(scope_row["targets"]),
        "exclusions": json.loads(scope_row["exclusions"]),
        "assetImpact": json.loads(scope_row["assetImpact"]),
    }
    allowed_tools = json.loads(scope_row["allowedTools"])
    profiles: Dict[str, List[str]] = {}
    try:
        from app.features.gateway.service import PROFILES
        for tool in allowed_tools:
            profiles[tool] = list(PROFILES.get(tool, {}).keys())
    except Exception:
        profiles = {t: [] for t in allowed_tools}

    actions = conn.execute(
        "SELECT * FROM actions WHERE runId = ? ORDER BY actionId", (run_id,)
    ).fetchall()
    history = [
        {
            "id": a["actionId"],
            "tool": a["tool"],
            "target": a["target"],
            "profile": a["profile"],
            "status": a["status"],
            "actionHash": a["actionHash"],
        }
        for a in actions
    ]

    findings_rows = conn.execute(
        "SELECT * FROM findings WHERE runId = ? AND status != 'rejected'", (run_id,)
    ).fetchall()
    findings = [
        {
            "id": f["findingId"],
            "title": f["title"],
            "severity": f["severity"],
            "asset": {"host": f["assetHost"], "port": f["assetPort"]},
            "service": f["assetProtocol"] or "",
            "status": f["status"],
        }
        for f in findings_rows
    ]

    # Derive inventory from confirmed or suspected findings' assets
    seen: Dict[str, Dict] = {}
    for f in findings_rows:
        key = f"{f['assetHost']}:{f['assetPort']}"
        if key not in seen:
            seen[key] = {"id": f["findingId"], "host": f["assetHost"],
                         "port": f["assetPort"], "service": f["assetProtocol"] or ""}
    inventory = list(seen.values())

    # Count LLM calls for this run to compute budget remaining
    llm_calls_used = conn.execute(
        "SELECT COUNT(*) AS n FROM llmCalls WHERE runId = ?", (run_id,)
    ).fetchone()["n"]

    return PlannerInput(
        scope=scope,
        allowedTools=allowed_tools,
        profiles=profiles,
        inventory=inventory,
        history=history,
        findings=findings,
        budgets={"llmCallsLeft": max(0, 40 - llm_calls_used), "iterationsLeft": MAX_ITERATIONS},
    )


def run_loop(
    conn: sqlite3.Connection,
    run_id: str,
    scope_id: str,
    gate: ActionGate,
    approvals: ApprovalQueue,
    adapters: Dict[str, Callable],
    sink: Optional[EventSink] = None,
) -> str:
    """Main orchestration loop. Returns the stopReason string."""
    iterations = 0
    consecutive_errors = 0
    last_error = ""
    seen_hashes: set = set()
    mode_row = conn.execute("SELECT mode FROM runs WHERE runId = ?", (run_id,)).fetchone()
    run_mode = mode_row["mode"] if mode_row else None

    while iterations < MAX_ITERATIONS:
        run_state = build_run_state(conn, run_id, scope_id)

        if run_state.budgets.get("llmCallsLeft", 0) <= 0:
            _stop(conn, run_id, "budgetExhausted", sink)
            return "budgetExhausted"

        # Ask planner
        try:
            proposal = get_next_proposal(run_state, run_id=run_id, conn=conn, mode=run_mode)
        except Exception as exc:
            record_entry(conn, actor="planner", event="plannerError",
                         payload={"runId": run_id, "error": str(exc)})
            consecutive_errors += 1
            last_error = f"Planner: {str(exc)[:300]}"
            if consecutive_errors >= MAX_CONSECUTIVE_ERRORS:
                _stop(conn, run_id, "errorThreshold", sink, detail=last_error)
                return "errorThreshold"
            iterations += 1
            continue

        consecutive_errors = 0

        if sink:
            sink.emit({
                "type": "planProposed",
                "runId": run_id,
                "decision": proposal.decision,
                "tool": proposal.tool,
                "rationale": proposal.rationale,
            })

        if proposal.decision == "stop":
            reason = proposal.stopReason or "plannerStop"
            _stop(conn, run_id, reason, sink)
            return reason

        # Execute action
        action = proposal.model_dump()

        # Deduplicate by action hash
        from app.features.gateway.service import action_hash
        a_hash = action_hash(proposal.tool, proposal.target, proposal.profile,
                             proposal.parameters or {})
        if a_hash in seen_hashes:
            _stop(conn, run_id, "repeatedProposal", sink)
            return "repeatedProposal"
        seen_hashes.add(a_hash)

        result = execute_action(
            conn,
            runId=run_id,
            action=action,
            gate=gate,
            adapters=adapters,
            approvals=approvals,
            sink=sink,
            step=iterations + 1,
        )

        if result["status"] == "done":
            consecutive_errors = 0
            # Store findings from adapter result
            adapter_findings = result.get("findings") or []
            for raw_f in adapter_findings:
                try:
                    asset = raw_f.get("asset") or {}
                    host = asset.get("host") or asset.get("url")
                    decision = check_target(conn, scope_id, host or "")
                    if decision["decision"] != "ALLOW":
                        record_entry(conn, actor="findings", event="findingOutOfScope",
                                     payload={"runId": run_id, "host": host,
                                              "reason": decision["decisionReason"]})
                        continue
                    stored = store_finding(conn, raw_f)
                    fid = stored["findingId"]
                    check_result = check_finding(
                        conn, fid,
                        inventory=[{"host": host, "port": asset.get("port")}],
                    )
                    event = "findingRejected" if not check_result["passed"] else "findingCreated"
                    if sink:
                        sink.emit({"type": event, "findingId": fid,
                                   "reason": check_result.get("rejectionReason")})
                except Exception as exc:
                    record_entry(conn, actor="findings", event="findingStoreError",
                                 payload={"error": str(exc)})
        elif result["status"] in ("failed", "timedOut"):
            consecutive_errors += 1
            last_error = (f"{action.get('tool')} {action.get('profile')} {result['status']}: "
                          f"{str(result.get('error'))[:300]}")
            if consecutive_errors >= MAX_CONSECUTIVE_ERRORS:
                _stop(conn, run_id, "errorThreshold", sink, detail=last_error)
                return "errorThreshold"

        iterations += 1

    _stop(conn, run_id, "iterationLimit", sink)
    return "iterationLimit"


def _stop(conn: sqlite3.Connection, run_id: str, reason: str,
          sink: Optional[EventSink], detail: Optional[str] = None) -> None:
    conn.execute(
        "UPDATE runs SET status = 'stopped', stopReason = ?, stopDetail = ?, endedAt = ? "
        "WHERE runId = ?",
        (reason, detail, utc_now_string(), run_id),
    )
    conn.commit()
    record_entry(conn, actor="loop", event="runStopped",
                 payload={"runId": run_id, "reason": reason, "detail": detail})
    if sink:
        sink.emit({"type": "runStopped", "runId": run_id, "stopReason": reason,
                   "stopDetail": detail})



