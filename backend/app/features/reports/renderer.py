"""HTML and PDF report renderer.

HTML uses Jinja2. PDF uses WeasyPrint, which needs the GTK native libraries
(libgobject and friends) on the host. When they are missing, render_pdf raises
RuntimeError and the caller reports PDF as unavailable instead of faking one.
"""

from datetime import datetime, timezone, timedelta
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

# IST is UTC+5:30
_IST = timezone(timedelta(hours=5, minutes=30))


def _iso_to_ist(iso: str) -> str:
    """Convert an ISO 8601 UTC string to a human-readable IST string."""
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        dt_ist = dt.astimezone(_IST)
        return dt_ist.strftime("%Y-%m-%d %H:%M:%S IST")
    except Exception:
        return iso


def render_html(report_data: dict, template_dir: str) -> str:
    """Render report_data into an HTML string using the Jinja2 template.

    Parameters
    ----------
    report_data:
        The structured dict returned by assemble_report().
    template_dir:
        Absolute path to the directory containing report.html.j2.

    Returns
    -------
    str
        Rendered HTML document as a string.
    """
    env = Environment(
        loader=FileSystemLoader(template_dir),
        autoescape=select_autoescape(["html", "j2"]),
    )
    env.filters["to_ist"] = _iso_to_ist

    template = env.get_template("report.html.j2")
    return template.render(**report_data)


def render_pdf(html_string: str) -> bytes:
    """Render HTML to PDF bytes via WeasyPrint.

    Raises RuntimeError when WeasyPrint or its native GTK libraries are not
    available on this host. The package alone is not enough on Windows.
    """
    try:
        from weasyprint import HTML
    except Exception as exc:  # ImportError or OSError from cffi
        raise RuntimeError(
            "PDF export requires WeasyPrint native libraries (GTK), "
            f"which are unavailable: {exc}"
        ) from exc
    return HTML(string=html_string).write_pdf()
