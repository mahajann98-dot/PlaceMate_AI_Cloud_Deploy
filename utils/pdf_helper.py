"""PDF upload validation and text extraction helper using PyPDF."""

from __future__ import annotations

import io
from typing import Tuple

from pypdf import PdfReader
from pypdf.errors import PdfReadError
from fpdf import FPDF

MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB limit for safe processing
MIN_EXTRACTED_CHARS = 50


class PDFExtractionError(Exception):
    """Raised when an uploaded PDF cannot be read or contains no extractable text."""


def extract_text_from_pdf(uploaded_file) -> Tuple[str, int]:
    """Validate an uploaded PDF and extract its text content.

    Returns a tuple of (extracted_text, page_count).
    Raises PDFExtractionError with a clear, beginner-friendly message on failure.
    """
    if uploaded_file is None:
        raise PDFExtractionError("Please upload a PDF resume first.")

    filename = getattr(uploaded_file, "name", "")
    if not filename.lower().endswith(".pdf"):
        raise PDFExtractionError("Invalid file type. Please upload a .pdf file.")

    file_bytes = uploaded_file.getvalue()
    if not file_bytes:
        raise PDFExtractionError("The uploaded PDF file is empty.")

    if len(file_bytes) > MAX_FILE_SIZE_BYTES:
        size_mb = len(file_bytes) / (1024 * 1024)
        raise PDFExtractionError(
            f"File is too large ({size_mb:.1f} MB). Please upload a PDF smaller than 5 MB."
        )

    try:
        reader = PdfReader(io.BytesIO(file_bytes))
    except PdfReadError as exc:
        raise PDFExtractionError(
            "Could not read this PDF file. It may be corrupted or not a valid PDF."
        ) from exc
    except Exception as exc:
        raise PDFExtractionError(f"Unexpected error reading PDF: {exc}") from exc

    if reader.is_encrypted:
        raise PDFExtractionError(
            "This PDF is password-protected. Please upload an unlocked PDF."
        )

    pages_text: list[str] = []
    for page in reader.pages:
        text = page.extract_text() or ""
        if text.strip():
            pages_text.append(text.strip())

    full_text = "\n\n".join(pages_text).strip()
    if len(full_text) < MIN_EXTRACTED_CHARS:
        raise PDFExtractionError(
            "Text extraction is unavailable for this file because it appears to be a scanned "
            "or image-only PDF. Please export your resume as a text-based PDF (from Word, "
            "Google Docs, or Canva) and upload it again."
        )

    return full_text, len(reader.pages)


def _latin1_safe(text: str) -> str:
    """Replace common Unicode punctuation so built-in PDF fonts never raise encoding errors."""
    replacements = {
        "—": "-",
        "–": "-",
        "•": "*",
        "“": '"',
        "”": '"',
        "‘": "'",
        "’": "'",
        "→": "->",
        "≥": ">=",
        "≤": "<=",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    return text.encode("latin-1", errors="replace").decode("latin-1")


def markdown_report_to_pdf_bytes(report_md: str) -> bytes:
    """Convert a PlaceMate AI Markdown report into clean A4 PDF bytes."""
    pdf = FPDF(format="A4")
    pdf.set_margins(15, 15, 15)
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    usable_width = pdf.epw

    for raw_line in report_md.splitlines():
        line = _latin1_safe(raw_line.strip())
        if not line:
            pdf.ln(3)
            continue

        pdf.set_x(pdf.l_margin)
        clean_line = line.replace("**", "").replace("*", "")
        if line.startswith("# "):
            pdf.set_font("Helvetica", "B", 16)
            pdf.set_text_color(15, 23, 42)
            pdf.multi_cell(usable_width, 8, clean_line[2:].strip())
            pdf.ln(2)
        elif line.startswith("## "):
            pdf.ln(2)
            pdf.set_font("Helvetica", "B", 12)
            pdf.set_text_color(91, 91, 214)
            pdf.multi_cell(usable_width, 7, clean_line[3:].strip())
            pdf.ln(1)
        elif line.startswith("- "):
            pdf.set_font("Helvetica", "", 10)
            pdf.set_text_color(30, 41, 59)
            pdf.multi_cell(usable_width, 5.5, f"- {clean_line[2:].strip()}")
        else:
            pdf.set_font("Helvetica", "", 10)
            pdf.set_text_color(30, 41, 59)
            pdf.multi_cell(usable_width, 5.5, clean_line)

    return bytes(pdf.output())
