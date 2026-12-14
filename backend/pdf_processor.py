"""PDF processing: text extraction with page-level source tracking."""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import fitz  # PyMuPDF


@dataclass
class PDFPage:
    """A single page of extracted text with source metadata."""

    page_number: int
    text: str
    document_name: str
    document_path: str
    char_count: int = 0

    def __post_init__(self) -> None:
        self.char_count = len(self.text or "")


@dataclass
class PDFDocument:
    """A fully extracted PDF document."""

    filename: str
    file_path: str
    file_hash: str
    num_pages: int
    pages: list[PDFPage] = field(default_factory=list)
    total_chars: int = 0
    error: Optional[str] = None

    @property
    def success(self) -> bool:
        return self.error is None and len(self.pages) == self.num_pages


def compute_file_hash(file_path: str | Path) -> str:
    """Compute SHA-256 hash of a file for duplicate detection."""
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_pdf(file_path: str | Path) -> PDFDocument:
    """Extract text from a PDF file, page by page.

    Returns a PDFDocument. On error, returns a document with error set and
    num_pages/pages possibly empty; caller must check .success.
    """
    file_path = Path(file_path)
    filename = file_path.name
    file_hash = compute_file_hash(file_path)

    doc = PDFDocument(
        filename=filename,
        file_path=str(file_path.resolve()),
        file_hash=file_hash,
        num_pages=0,
        pages=[],
        total_chars=0,
    )

    try:
        pdf = fitz.open(str(file_path))
        doc.num_pages = pdf.page_count
        for i, page in enumerate(pdf, start=1):
            text = page.get_text("text") or ""
            text = _clean_text(text)
            doc.pages.append(
                PDFPage(
                    page_number=i,
                    text=text,
                    document_name=filename,
                    document_path=str(file_path.resolve()),
                )
            )
        doc.total_chars = sum(len(p.text) for p in doc.pages)
        pdf.close()
    except Exception as exc:  # noqa: BLE001
        doc.error = f"Failed to extract PDF '{filename}': {exc}"

    return doc


def _clean_text(text: str) -> str:
    """Basic text cleaning: normalize whitespace, strip null chars."""
    if not text:
        return ""
    text = text.replace("\x00", "")
    # collapse excessive blank lines but preserve paragraph breaks
    lines = [ln.strip() for ln in text.splitlines()]
    cleaned = "\n".join(ln for ln in lines if ln)
    return cleaned.strip()


def preview_text(document: PDFDocument, max_pages: int = 3, max_chars: int = 1500) -> str:
    """Return a human-readable preview of the first pages of a document."""
    parts = []
    chars = 0
    for page in document.pages[:max_pages]:
        snippet = page.text[:max_chars - chars]
        parts.append(f"--- Page {page.page_number} ---\n{snippet}")
        chars += len(snippet)
        if chars >= max_chars:
            break
    return "\n\n".join(parts)
