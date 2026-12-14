"""Tests for chunking."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from backend.chunking import chunk_pages, Chunk
from backend.pdf_processor import PDFPage


def _make_pages():
    return [
        PDFPage(page_number=1, text="A " * 300, document_name="d.pdf", document_path="/d.pdf"),
        PDFPage(page_number=2, text="B " * 200, document_name="d.pdf", document_path="/d.pdf"),
    ]


def test_chunk_basic():
    pages = _make_pages()
    chunks = chunk_pages(pages, chunk_size=100, chunk_overlap=20)
    assert len(chunks) > 0
    for c in chunks:
        assert isinstance(c, Chunk)
        assert c.char_count > 0
        assert c.page_number in (1, 2)
        assert c.document_name == "d.pdf"


def test_chunk_overlap_smaller_than_size():
    pages = _make_pages()
    chunks = chunk_pages(pages, chunk_size=100, chunk_overlap=20)
    # page 1 (600 chars) -> chunks of 100 with 20 overlap => about 7 chunks
    p1 = [c for c in chunks if c.page_number == 1]
    assert len(p1) > 1


def test_chunk_invalid():
    pages = _make_pages()
    try:
        chunk_pages(pages, chunk_size=100, chunk_overlap=100)
        assert False, "Should have raised ValueError"
    except ValueError:
        pass

    try:
        chunk_pages(pages, chunk_size=0, chunk_overlap=0)
        assert False, "Should have raised ValueError"
    except ValueError:
        pass


def test_empty_page_skipped():
    pages = [
        PDFPage(page_number=1, text="", document_name="d.pdf", document_path="/d.pdf"),
        PDFPage(page_number=2, text="Hello world", document_name="d.pdf", document_path="/d.pdf"),
    ]
    chunks = chunk_pages(pages, chunk_size=100, chunk_overlap=10)
    assert len(chunks) == 1
    assert chunks[0].page_number == 2
