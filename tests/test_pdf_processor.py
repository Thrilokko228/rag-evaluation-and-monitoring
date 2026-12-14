"""Tests for pdf_processor."""

import os
import sys

import fitz  # PyMuPDF

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from backend.pdf_processor import extract_pdf, compute_file_hash, preview_text


def test_extract_synthetic_pdf(tmp_path):
    pdf_path = tmp_path / "test.pdf"
    doc = fitz.open()
    page1 = doc.new_page()
    page1.insert_text((72, 72), "Hello world. This is a test document about RAG.")
    page2 = doc.new_page()
    page2.insert_text((72, 72), "Second page content here.")
    doc.save(str(pdf_path))
    doc.close()

    result = extract_pdf(str(pdf_path))
    assert result.success
    assert result.num_pages == 2
    assert "Hello world" in result.pages[0].text
    assert result.pages[0].page_number == 1
    assert result.pages[1].page_number == 2
    assert result.total_chars > 0


def test_compute_file_hash_deterministic(tmp_path):
    p1 = tmp_path / "a.txt"
    p2 = tmp_path / "b.txt"
    p1.write_text("same content")
    p2.write_text("same content")
    assert compute_file_hash(str(p1)) == compute_file_hash(str(p2))


def test_preview_text_limits():
    class FakePage:
        def __init__(self, num, text):
            self.page_number = num
            self.text = text
            self.document_name = "x.pdf"
            self.document_path = "/x/x.pdf"

    class FakeDoc:
        filename = "x.pdf"
        file_path = "/x/x.pdf"
        file_hash = "abc"
        num_pages = 5
        pages = [FakePage(i, f"page {i} text") for i in range(1, 6)]
        total_chars = sum(len(p.text) for p in pages)
        error = None

        @property
        def success(self):
            return True

    preview = preview_text(FakeDoc(), max_pages=2, max_chars=50)
    assert "page 1" in preview
    assert "Page 1" in preview
