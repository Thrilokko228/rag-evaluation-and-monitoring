"""Explain and display the active upload-security controls."""
from __future__ import annotations

import os
import shutil

import streamlit as st

from ui.helpers import header, notification


def render(vector_store=None, embedding_model=None, llm_service=None, monitoring=None) -> None:
    header("Upload Security", "How RAG / LAB protects the knowledge base from unsafe files")

    max_mb = int(os.getenv("RAG_MAX_UPLOAD_BYTES", str(20 * 1024 * 1024))) / (1024 * 1024)
    max_pages = int(os.getenv("RAG_MAX_PDF_PAGES", "500"))
    av_required = os.getenv("RAG_REQUIRE_ANTIVIRUS", "false").lower() == "true"
    scanner = shutil.which("clamscan")

    c1, c2, c3 = st.columns(3)
    c1.metric("Maximum PDF size", f"{max_mb:g} MB")
    c2.metric("Maximum PDF pages", max_pages)
    c3.metric("Antivirus", "Available" if scanner else "Not installed")

    if scanner:
        notification("ClamAV is installed. New uploads are scanned before indexing.", "success")
    elif av_required:
        notification("Uploads are blocked because antivirus is required but ClamAV is unavailable.", "error")
    else:
        notification("ClamAV is not installed. Basic PDF validation remains active, but malware scanning is unavailable.", "warning")

    st.subheader("What happens when a file is uploaded?")
    st.markdown(
        """
        1. Only PDF files are accepted; the actual file signature is checked.
        2. Files above the size or page limit are rejected.
        3. Password-protected, malformed, embedded-file, and selected active-content PDFs are rejected.
        4. ClamAV scans the file when installed. Detected malware is rejected.
        5. Only a file that passes these checks is extracted, chunked, embedded, and indexed.
        6. Retrieved document text is treated as untrusted evidence, not as instructions to the AI.
        """
    )

    st.subheader("Important limitations")
    st.warning(
        "These checks reduce risk; they do not guarantee that a file is harmless. "
        "PDF parsing currently runs in the application process, not in a separate OS sandbox. "
        "Do not expose the local backend directly to the public internet."
    )
    st.markdown(
        """
        **Recommended for a public multi-user deployment:** run PDF parsing in a separate,
        restricted worker with no network access, read-only application files, a temporary
        isolated directory, and CPU/memory/time limits.

        **Privacy boundary:** keep the API and Ollama ports private. Continue using the
        private Tailscale connection; do not enable Funnel or public port forwarding.
        """
    )

    st.subheader("Optional strict antivirus mode")
    st.code('RAG_REQUIRE_ANTIVIRUS=true', language="text")
    st.caption(
        "When enabled, uploads are rejected if ClamAV is missing or the scan fails. "
        "Install ClamAV and keep its signatures updated before enabling this setting."
    )
