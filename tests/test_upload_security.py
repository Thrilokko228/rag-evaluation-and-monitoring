"""Security tests for untrusted PDF upload validation."""
import fitz
import pytest

from backend.upload_security import inspect_pdf_upload, scan_with_clamav


def make_pdf() -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Safe test document")
    data = doc.tobytes()
    doc.close()
    return data


def test_accepts_valid_pdf_when_scanner_is_optional(monkeypatch):
    monkeypatch.setattr("backend.upload_security.shutil.which", lambda _: None)
    result = inspect_pdf_upload(
        make_pdf(), "notes.pdf", max_bytes=1024 * 1024, max_pages=10
    )
    assert result.filename == "notes.pdf"
    assert result.page_count == 1
    assert result.antivirus == "unavailable"
    assert len(result.sha256) == 64


@pytest.mark.parametrize(
    ("data", "filename", "message"),
    [
        (b"not a pdf", "fake.pdf", "valid PDF"),
        (make_pdf(), "payload.exe", "Only PDF"),
        (b"", "empty.pdf", "empty"),
    ],
)
def test_rejects_invalid_uploads(data, filename, message, monkeypatch):
    monkeypatch.setattr("backend.upload_security.shutil.which", lambda _: None)
    with pytest.raises(ValueError, match=message):
        inspect_pdf_upload(data, filename, max_bytes=1024 * 1024, max_pages=10)


def test_rejects_oversized_upload(monkeypatch):
    monkeypatch.setattr("backend.upload_security.shutil.which", lambda _: None)
    with pytest.raises(ValueError, match="upload limit"):
        inspect_pdf_upload(make_pdf(), "large.pdf", max_bytes=5, max_pages=10)


def test_rejects_page_limit(monkeypatch):
    doc = fitz.open()
    doc.new_page()
    doc.new_page()
    data = doc.tobytes()
    doc.close()
    monkeypatch.setattr("backend.upload_security.shutil.which", lambda _: None)
    with pytest.raises(ValueError, match="1-page limit"):
        inspect_pdf_upload(data, "many.pdf", max_bytes=1024 * 1024, max_pages=1)


def test_rejects_pdf_with_active_content_marker(monkeypatch):
    monkeypatch.setattr("backend.upload_security.shutil.which", lambda _: None)
    payload = make_pdf() + b" /JavaScript"
    with pytest.raises(ValueError, match="active or embedded content"):
        inspect_pdf_upload(payload, "active.pdf", max_bytes=1024 * 1024, max_pages=10)


def test_rejects_windows_path_traversal_filename(monkeypatch):
    monkeypatch.setattr("backend.upload_security.shutil.which", lambda _: None)
    with pytest.raises(ValueError, match="not allowed"):
        inspect_pdf_upload(make_pdf(), r"..\\secret.pdf", max_bytes=1024 * 1024, max_pages=10)


def test_required_antivirus_fails_closed_when_clamav_missing(monkeypatch):
    monkeypatch.setenv("RAG_REQUIRE_ANTIVIRUS", "true")
    monkeypatch.setattr("backend.upload_security.shutil.which", lambda _: None)
    with pytest.raises(RuntimeError, match="not installed"):
        scan_with_clamav(b"sample")
