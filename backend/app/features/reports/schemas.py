"""Report record schema, docs/08 section 3."""

from typing import Optional
from pydantic import BaseModel


class ReportRecord(BaseModel):
    """Represents a generated report stored on disk."""

    reportId: str
    runId: str
    title: str
    generatedAt: str          # ISO 8601 UTC
    htmlPath: str
    pdfPath: Optional[str] = None   # planned — WeasyPrint not yet installed
    status: str               # "generated" | "error"
