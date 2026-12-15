"""Defensive validation for untrusted PDF uploads.

Validation and antivirus scanning reduce risk but are not a sandbox and cannot
guarantee malware detection. Run parsing in an OS-restricted worker for public
multi-user deployments.
"""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class UploadInspection:
    filename: str
    page_count: int
    sha256: str
    antivirus: str


_DANGEROUS_PDF_TOKENS = re.compile(
    rb"/(?:JavaScript|JS|Launch|EmbeddedFile|RichMedia|SubmitForm|ImportData)\\b",
    re.IGNORECASE,
)


def inspect_pdf_upload(
    data: bytes,
    filename: str,
    *,
    max_bytes: int,
    max_pages: int,
) -> UploadInspection:
    """Validate PDF bytes and scan them before extraction/indexing."""
    if not filename or Path(filename.replace("\\\\", "/")).suffix.lower() != ".pdf":
        raise ValueError("Only PDF files are accepted.")
    safe_name = Path(filename.replace("\\\\", "/")).name
    if safe_name in {"", ".", ".."} or safe_name.startswith("."):
        raise ValueError("The uploaded filename is not allowed.")
    if not data:
        raise ValueError("The uploaded file is empty.")
    if len(data) > max_bytes:
        raise ValueError(f"File exceeds the {max_bytes // (1024 * 1024)} MB upload limit.")
    if b"%PDF-" not in data[:1024]:
        raise ValueError("The file content is not a valid PDF.")
    if _DANGEROUS_PDF_TOKENS.search(data):
        raise ValueError("PDF contains potentially active or embedded content and was rejected.")

    try:
        import fitz

        doc = fitz.open(stream=data, filetype="pdf")
        try:
            if doc.is_encrypted:
                raise ValueError("Password-protected PDFs are not accepted.")
            if doc.page_count < 1:
                raise ValueError("The PDF contains no pages.")
            if doc.page_count > max_pages:
                raise ValueError(f"PDF exceeds the {max_pages}-page limit.")
            if doc.embfile_count() > 0:
                raise ValueError("PDFs containing embedded files are not accepted.")

            # Inspect parsed indirect objects too; active actions may be stored
            # outside the document catalog. This is a conservative deny-list.
            for xref in range(1, doc.xref_length()):
                try:
                    obj = doc.xref_object(xref, compressed=False).encode("utf-8", "ignore")
                except Exception:
                    continue
                if _DANGEROUS_PDF_TOKENS.search(obj):
                    raise ValueError("PDF contains potentially active or embedded content and was rejected.")
            pages = doc.page_count
        finally:
            doc.close()
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("The PDF is malformed or could not be safely inspected.") from exc

    av_status = scan_with_clamav(data)
    return UploadInspection(
        filename=safe_name,
        page_count=pages,
        sha256=hashlib.sha256(data).hexdigest(),
        antivirus=av_status,
    )


def scan_with_clamav(data: bytes) -> str:
    """Scan stdin with ClamAV when available; optionally fail closed."""
    required = os.getenv("RAG_REQUIRE_ANTIVIRUS", "false").lower() == "true"
    scanner = shutil.which("clamscan")
    if not scanner:
        if required:
            raise RuntimeError("Antivirus scanning is required but ClamAV is not installed.")
        return "unavailable"
    try:
        result = subprocess.run(
            [scanner, "--no-summary", "-"],
            input=data,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=20,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("Antivirus scan timed out; upload rejected.") from exc
    if result.returncode == 0:
        return "clean"
    if result.returncode == 1:
        raise ValueError("Malware was detected; upload rejected.")
    if required:
        raise RuntimeError("Antivirus scanner failed; upload rejected.")
    return "scan-error"
