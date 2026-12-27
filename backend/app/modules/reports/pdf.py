"""PDF export with WeasyPrint (SRS 8.3)."""

import subprocess
from html import escape
from typing import Any

from app.core.config import get_settings
from app.core.errors import AppError

STYLE = ("@page { margin: 2cm; @bottom-right { content: counter(page); } } "
         "body { font-family: sans-serif; line-height: 1.5; } h1, h2 { color: #0b1f3a; } "
         "p { white-space: pre-wrap; } blockquote { border-left: 3px solid #0b7678; "
         "margin: 8px 0; padding-left: 12px; }")


def to_html(content: dict[str, Any]) -> str:
    parts = [f"<style>{STYLE}</style><title>{escape(content['title'])}</title>",
             f"<h1>{escape(content['title'])}</h1>"]
    for section in content["sections"]:
        parts.append(f"<h2>{escape(section['heading'])}</h2><p>{escape(section['text'])}</p>")
        for q in section["quotes"]:
            label = "" if q["problem"] else (
                f" ({q['speaker']}, {q['source']}, "
                f"{q['start_ms'] // 60000:02}:{q['start_ms'] // 1000 % 60:02})")
            parts.append(f"<blockquote>{escape('“' + q['text'] + '”' + label)}</blockquote>")
    return '<meta charset="utf-8">' + "".join(parts)


def run_program(path: str, html: str) -> bytes:
    """Standalone WeasyPrint. All report text is escaped, so it cannot request resources."""
    try:
        done = subprocess.run([path, "--encoding", "utf-8", "-", "-"], input=html.encode(),
                              capture_output=True, timeout=60, check=True)
    except (OSError, subprocess.SubprocessError) as error:
        raise AppError(503, "pdf_unavailable", "The PDF program could not run.") from error
    return done.stdout


def build(content: dict[str, Any]) -> bytes:
    if program := get_settings().weasyprint_exe:
        return run_program(program, to_html(content))
    try:  # imported here so the rest of the system runs without the native libraries
        from weasyprint import HTML
    except (ImportError, OSError) as error:
        raise AppError(503, "pdf_unavailable",
                       "PDF export needs the Pango libraries on the server.") from error

    def no_fetch(url: str) -> dict[str, Any]:
        raise ValueError("External resources are not allowed")

    result: bytes = HTML(string=to_html(content), url_fetcher=no_fetch).write_pdf()
    return result
