"""Reports router, docs/08 section 3.

POST /reports/runs/{run_id}     generate a report for a run
GET  /reports/{report_id}/html  serve the HTML report
GET  /reports/{report_id}/pdf   serve the PDF, or 501 when WeasyPrint cannot
                                load its native libraries on this host

PDF is generated at report time. When rendering fails the HTML report is still
returned and the PDF endpoint explains why, rather than inventing a document.
"""

from pathlib import Path

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse, HTMLResponse

from app.features.reports.service import generate_report
from app.shared.db import get_conn

router = APIRouter(prefix="/reports", tags=["reports"])

# In-memory index: reportId -> {"htmlPath": str, "pdfPath": str | None,
#                               "pdfError": str | None}
_REPORT_INDEX: dict[str, dict] = {}


@router.post("/runs/{run_id}", status_code=status.HTTP_201_CREATED)
async def post_generate_report(run_id: str) -> dict:
    """Generate a report for a run and return its metadata."""
    conn = get_conn()
    try:
        result = generate_report(conn, run_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "notFound", "message": str(exc)},
        ) from exc
    finally:
        conn.close()

    _REPORT_INDEX[result["reportId"]] = {
        "htmlPath": result["htmlPath"],
        "pdfPath": result.get("pdfPath"),
        "pdfError": result.get("pdfError"),
    }
    return {
        "reportId": result["reportId"],
        "runId": result["runId"],
        "generatedAt": result["generatedAt"],
        "htmlPath": result["htmlPath"],
        "pdfPath": result.get("pdfPath"),
        "pdfError": result.get("pdfError"),
        "status": result["status"],
    }


@router.get("/{report_id}/html", response_class=HTMLResponse)
async def get_report_html(report_id: str) -> HTMLResponse:
    """Return the HTML report as a text/html response."""
    entry = _REPORT_INDEX.get(report_id)
    if not entry or not Path(entry["htmlPath"]).exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "notFound", "message": f"Report {report_id!r} not found"},
        )
    content = Path(entry["htmlPath"]).read_text(encoding="utf-8")
    return HTMLResponse(content=content, status_code=200)


@router.get("/{report_id}/pdf")
async def get_report_pdf(report_id: str):
    """Return the generated PDF, or an honest 501 when rendering was unavailable."""
    entry = _REPORT_INDEX.get(report_id)
    if not entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "notFound", "message": f"Report {report_id!r} not found"},
        )
    pdf_path = entry.get("pdfPath")
    if not pdf_path or not Path(pdf_path).exists():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error": "pdfUnavailable",
                "message": entry.get("pdfError")
                or "PDF was not generated for this report",
            },
        )
    return FileResponse(
        pdf_path, media_type="application/pdf", filename=f"{report_id}.pdf"
    )
