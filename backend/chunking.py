"""Text chunking with page-level source tracking and config size/overlap."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from backend.pdf_processor import PDFPage


@dataclass
class Chunk:
    """A text chunk with source provenance."""

    text: str
    document_name: str
    document_path: str
    page_number: int
    chunk_index: int
    char_count: int = 0
    start_char: int = 0
    end_char: int = 0

    def __post_init__(self) -> None:
        self.char_count = len(self.text or "")


def chunk_pages(
    pages: Iterable[PDFPage],
    chunk_size: int = 500,
    chunk_overlap: int = 50,
) -> list[Chunk]:
    """Split each page's text into overlapping chunks.

    Chunking is performed per-page so page numbers remain accurate.
    Overlap is applied within a page; chunks do not span pages.
    """
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if chunk_overlap < 0:
        raise ValueError("chunk_overlap must be non-negative")
    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size")

    chunks: list[Chunk] = []
    for page in pages:
        text = page.text
        if not text:
            continue
        page_chunks = _split_text(text, chunk_size, chunk_overlap)
        for idx, (start, end, piece) in enumerate(page_chunks):
            chunks.append(
                Chunk(
                    text=piece,
                    document_name=page.document_name,
                    document_path=page.document_path,
                    page_number=page.page_number,
                    chunk_index=idx,
                    start_char=start,
                    end_char=end,
                )
            )
    return chunks


def _split_text(text: str, chunk_size: int, chunk_overlap: int) -> list[tuple[int, int, str]]:
    """Split a single string into overlapping character windows."""
    result: list[tuple[int, int, str]] = []
    n = len(text)
    if n <= chunk_size:
        result.append((0, n, text))
        return result

    start = 0
    while start < n:
        end = min(start + chunk_size, n)
        piece = text[start:end]
        result.append((start, end, piece))
        if end >= n:
            break
        start = end - chunk_overlap
        if start < 0:
            start = 0
    return result
