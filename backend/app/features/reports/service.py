"""Report assembly and generation service, docs/08 section 2.

assemble_report  -- builds a structured dict from the database
generate_report  -- renders HTML via Jinja2 and saves it to disk

PDF rendering (WeasyPrint) is planned (partial).
"""

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from app.features.assist.api import write_report_text
from app.features.reports.renderer import render_html, render_pdf
from app.shared.ids import make_id

# Template directory sits next to this file.
_TEMPLATE_DIR = str(Path(__file__).parent / "templates")

# Reports are written here (created on first use).
_REPORTS_DIR = Path(__file__).parent.parent.parent.parent / "reports"


def _next_report_id() -> str:
    """Return the next free RPT id so two reports never overwrite each other."""
    existing = {path.stem for path in _REPORTS_DIR.glob("RPT-*.html")}
    number = 1
    while make_id("RPT", number) in existing:
        number += 1
    return make_id("RPT", number)


def _json_col(value) -> list | dict:
    """Parse a JSON column that may already be a Python object."""
    if isinstance(value, (list, dict)):
        return value
    try:
        return json.loads(value) if value else []
    except Exception:
        return []


def _steps(conn: sqlite3.Connection, run_id: str, actions: list) -> list:
    """Each step of the run with the analyst's decision, where one was needed."""
    decisions = {row["actionId"]: row for row in conn.execute(
        "SELECT actionId, decision, approver, reason, decidedAt FROM approvals WHERE runId = ?",
        (run_id,))}
    steps = []
    for action in sorted(actions, key=lambda a: a["actionId"]):
        held = decisions.get(action["actionId"])
        steps.append({
            **{k: action.get(k) for k in ("tool", "profile", "target", "status",
                                          "startedAt", "endedAt", "error")},
            **{k: (held[k] if held else None)
               for k in ("decision", "approver", "reason", "decidedAt")},
        })
    return steps


# ---------------------------------------------------------------------------
# assemble_report
# ---------------------------------------------------------------------------

def assemble_report(conn: sqlite3.Connection, run_id: str) -> dict:
    """Query the database and return a structured report dict for run_id.

    The returned dict contains six sections per docs/08:
        executiveSummary, methodology, findings,
        severityDistribution, impactRemediation, limitations

    Raises ValueError if the run is not found.
    """
    run_row = conn.execute(
        "SELECT * FROM runs WHERE runId = ?", (run_id,)
    ).fetchone()
    if run_row is None:
        raise ValueError(f"Run {run_id!r} not found")

    run = dict(run_row)

    # Scope
    scope_row = conn.execute(
        "SELECT * FROM scopes WHERE scopeId = ?", (run["scopeId"],)
    ).fetchone()
    scope = dict(scope_row) if scope_row else {}
    if scope:
        scope["targets"] = _json_col(scope.get("targets"))
        scope["exclusions"] = _json_col(scope.get("exclusions"))
        scope["allowedTools"] = _json_col(scope.get("allowedTools"))

    # Actions
    action_rows = conn.execute(
        "SELECT * FROM actions WHERE runId = ? ORDER BY startedAt", (run_id,)
    ).fetchall()
    actions = [dict(r) for r in action_rows]

    # Findings
    finding_rows = conn.execute(
        "SELECT * FROM findings WHERE runId = ? ORDER BY firstSeen, findingId",
        (run_id,),
    ).fetchall()
    findings_raw = [dict(r) for r in finding_rows]

    # Attach evidence to each finding
    findings_list = []
    for f in findings_raw:
        ev_rows = conn.execute(
            "SELECT * FROM evidence WHERE findingId = ?", (f["findingId"],)
        ).fetchall()
        f["evidenceItems"] = [dict(e) for e in ev_rows]
        f["sources"] = _json_col(f.get("sources"))
        f["cwe"] = _json_col(f.get("cwe"))
        f["cve"] = _json_col(f.get("cve"))
        findings_list.append(f)

    # Worst first. Rejected findings are listed apart and counted nowhere.
    sev_order = ["critical", "high", "medium", "low", "info"]
    rejected = [f for f in findings_list if f.get("status") == "rejected"]
    findings_list = sorted(
        (f for f in findings_list if f.get("status") != "rejected"),
        key=lambda f: sev_order.index((f.get("severity") or "info").lower()))

    steps = _steps(conn, run_id, actions)
    coverage = [f"{s['tool']} {s['profile']} on {s['target']}: {s['error'] or s['status']}"
                for s in steps if s["error"] or s["status"] != "done"]

    debate_rows = conn.execute(
        "SELECT findingId, result FROM debateResults WHERE findingId IN "
        "(SELECT findingId FROM findings WHERE runId = ?)", (run_id,)
    ).fetchall()
    debates = [{"findingId": row["findingId"], "result": _json_col(row["result"])}
               for row in debate_rows]

    # Severity distribution
    dist: dict[str, int] = {s: 0 for s in sev_order}
    for f in findings_list:
        sev = (f.get("severity") or "info").lower()
        dist[sev] = dist.get(sev, 0) + 1

    # Audit entries (last 20 for methodology context)
    audit_rows = conn.execute(
        "SELECT * FROM auditEntries ORDER BY seq DESC LIMIT 20"
    ).fetchall()
    audit_entries = [dict(r) for r in audit_rows]

    # Executive summary
    confirmed = sum(1 for f in findings_list if f.get("status") == "confirmed")
    suspected = sum(1 for f in findings_list if f.get("status") == "suspected")
    total = len(findings_list)

    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    title = f"VAPT Report — Run {run_id}"

    return {
        "reportId": make_id("RPT", 0),   # caller may override
        "runId": run_id,
        "title": title,
        "generatedAt": generated_at,
        "mode": run.get("mode", "UNKNOWN"),
        # Section 1
        "executiveSummary": {
            "runId": run_id,
            "mode": run.get("mode"),
            "status": run.get("status"),
            "startedAt": run.get("startedAt"),
            "endedAt": run.get("endedAt"),
            "request": run.get("request"),
            "totalFindings": total,
            "confirmed": confirmed,
            "suspected": suspected,
            "severityDistribution": dist,
        },
        # Section 2
        "methodology": {
            "scope": scope,
            "actionsExecuted": len(actions),
            "actions": actions,
            "steps": steps,
            "auditEntries": audit_entries,
        },
        # Section 3
        "findings": findings_list,
        "rejected": rejected,
        "coverage": coverage,
        # Section 4
        "severityDistribution": dist,
        # Section 5
        "impactRemediation": {
            "note": (
                "Fix advice marked as AI written is a suggestion from a model. "
                "Nobody has verified it, and it changes no severity or status."
            ),
            "findings": findings_list,
            "debates": debates,
        },
        # Section 6
        "limitations": [
            "A step marked done means the tool finished, not that it covered the whole target.",
            "This report was generated by an automated agent (Warrant). "
            "All findings labelled SUSPECTED require manual confirmation.",
            "AI-generated inferences are marked clearly and must not be "
            "treated as expert security advice without human review.",
            "PDF export requires WeasyPrint native libraries (GTK) on the report "
            "host. When they are unavailable, the HTML report is authoritative.",
            f"Run mode: {run.get('mode', 'UNKNOWN')}. "
            "REPLAY and IMPORT runs use recorded or imported data.",
            "Scope is limited to targets listed in the scope document. "
            "Findings outside the scope may exist but are not reported.",
        ],
    }


# ---------------------------------------------------------------------------
# generate_report
# ---------------------------------------------------------------------------

def generate_report(conn: sqlite3.Connection, run_id: str) -> dict:
    """Assemble, render to HTML, save to disk, and return metadata.

    Returns a dict with: reportId, runId, htmlPath, status.
    PDF (WeasyPrint) is planned (partial); pdfPath is None for now.
    """
    data = assemble_report(conn, run_id)

    _REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    report_id = _next_report_id()
    data["reportId"] = report_id
    data["ai"] = write_report_text(conn, run_id, data["mode"])
    html_path = _REPORTS_DIR / f"{report_id}.html"

    html_content = render_html(data, _TEMPLATE_DIR)
    html_path.write_text(html_content, encoding="utf-8")

    pdf_path = None
    pdf_error = None
    try:
        pdf_bytes = render_pdf(html_content)
        target = _REPORTS_DIR / f"{report_id}.pdf"
        target.write_bytes(pdf_bytes)
        pdf_path = str(target)
    except RuntimeError as exc:
        # Honest failure path: HTML exists, PDF does not.
        pdf_error = str(exc)

    return {
        "reportId": report_id,
        "runId": run_id,
        "title": data["title"],
        "generatedAt": data["generatedAt"],
        "htmlPath": str(html_path),
        "pdfPath": pdf_path,
        "pdfError": pdf_error,
        "status": "generated",
    }
