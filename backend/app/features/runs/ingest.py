"""Store what an adapter returned, keeping only findings that are in scope."""

import sqlite3
from typing import Optional

from app.features.audit.api import record_entry
from app.features.evidence.service import check_finding, evidence_problem
from app.features.findings.service import add_source, find_repeat, store_finding
from app.features.runs.service import EventSink
from app.features.scope.api import check_target


def store_adapter_findings(conn: sqlite3.Connection, run_id: str, scope_id: str,
                           findings: list, sink: Optional[EventSink] = None) -> None:
    for raw_f in findings:
        try:
            asset = raw_f.get("asset") or {}
            host = asset.get("host") or asset.get("url")
            decision = check_target(conn, scope_id, host or "")
            if decision["decision"] != "ALLOW":
                record_entry(conn, actor="findings", event="findingOutOfScope",
                             payload={"runId": run_id, "host": host,
                                      "reason": decision["decisionReason"]})
                continue
            repeat = find_repeat(conn, raw_f)
            if repeat:  # a later scan or another tool saw the same problem
                problem = evidence_problem(conn, raw_f)
                if problem is None:
                    add_source(conn, repeat, raw_f)
                record_entry(conn, actor="findings", event="findingRepeated",
                             payload={"runId": run_id, "findingId": repeat,
                                      "evidenceProblem": problem})
                continue
            fid = store_finding(conn, raw_f)["findingId"]
            check_result = check_finding(
                conn, fid, inventory=[{"host": host, "port": asset.get("port")}],
            )
            event = "findingRejected" if not check_result["passed"] else "findingCreated"
            if sink:
                sink.emit({"type": event, "findingId": fid,
                           "reason": check_result.get("rejectionReason")})
        except Exception as exc:
            record_entry(conn, actor="findings", event="findingStoreError",
                         payload={"error": str(exc)})
