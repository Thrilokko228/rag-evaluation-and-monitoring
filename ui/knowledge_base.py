"""PDF Knowledge Base (Section B)."""

from __future__ import annotations

import os
import streamlit as st

from backend.chunking import chunk_pages
from backend.embeddings import EmbeddingModel, save_embeddings_cache, texts_hash
from backend.monitoring import Monitoring
from backend.pdf_processor import extract_pdf, preview_text
from backend.upload_security import inspect_pdf_upload
from backend.vector_store import VectorStore
from config import DEFAULT_CHUNK_OVERLAP, DEFAULT_CHUNK_SIZE, DOCUMENTS_DIR, UPLOADS_DIR
from database.db import get_connection, transaction
from database.models import init_schema
from ui.helpers import card, header, notification, pill


def _init_documents_table() -> None:
    with transaction() as conn:
        init_schema(conn)


def render(
    vector_store: VectorStore,
    embedding_model: EmbeddingModel,
    monitoring: Monitoring,
) -> None:
    header("PDF Knowledge Base", "Upload, index, and manage your document corpus")

    st.subheader("Upload PDFs")
    uploaded = st.file_uploader(
        "Select one or more PDF files",
        type=["pdf"],
        accept_multiple_files=True,
        key="kb_upload_pdf",
    )

    col1, col2, col3 = st.columns(3)
    with col1:
        chunk_size = st.number_input(
            "Chunk size", min_value=100, max_value=4000,
            value=DEFAULT_CHUNK_SIZE, step=50, key="kb_chunk_size",
        )
    with col2:
        chunk_overlap = st.number_input(
            "Chunk overlap", min_value=0, max_value=1000,
            value=DEFAULT_CHUNK_OVERLAP, step=10, key="kb_chunk_overlap",
        )
    with col3:
        reindex = st.checkbox("Re-index if already present", value=False, key="kb_reindex")

    if uploaded and st.button("Index uploaded PDFs", key="kb_index_btn"):
        _index_uploads(uploaded, chunk_size, chunk_overlap, reindex,
                       vector_store, embedding_model, monitoring)

    st.divider()

    # Existing documents
    st.subheader("Indexed Documents")
    _render_document_list(vector_store, monitoring)


def _index_uploads(uploaded_files, chunk_size, chunk_overlap, reindex,
                   vector_store, embedding_model, monitoring) -> None:
    _init_documents_table()
    progress = st.progress(0)
    status = st.empty()

    total = len(uploaded_files)
    for i, ufile in enumerate(uploaded_files):
        status.text(f"Processing {ufile.name} ({i+1}/{total})")
        # Validate untrusted bytes before writing them to the upload directory.
        raw = ufile.getvalue()
        max_bytes = int(os.getenv("RAG_MAX_UPLOAD_BYTES", str(20 * 1024 * 1024)))
        max_pages = int(os.getenv("RAG_MAX_PDF_PAGES", "500"))
        try:
            inspection = inspect_pdf_upload(
                raw, ufile.name, max_bytes=max_bytes, max_pages=max_pages
            )
        except (ValueError, RuntimeError) as exc:
            notification(f"Rejected {ufile.name}: {exc}", "error")
            progress.progress((i + 1) / total)
            continue

        save_path = UPLOADS_DIR / inspection.filename
        with open(save_path, "wb") as f:
            f.write(raw)

        # Duplicate detection by the already-computed SHA-256 digest.
        fhash = inspection.sha256
        with get_connection() as conn:
            existing = conn.execute(
                "SELECT id, status FROM documents WHERE file_hash = ?", (fhash,)
            ).fetchone()

        if existing and not reindex:
            status.text(f"Skipping {ufile.name} — already indexed (id {existing['id']})")
            progress.progress((i + 1) / total)
            continue

        # Extract
        doc = extract_pdf(save_path)
        if not doc.success:
            notification(f"Failed to extract {ufile.name}: {doc.error}", "error")
            with transaction() as conn:
                conn.execute(
                    "INSERT OR REPLACE INTO documents "
                    "(filename, file_path, file_hash, num_pages, num_chunks, status, error_message, created_at) "
                    "VALUES (?, ?, ?, ?, ?, 'failed', ?, ?)",
                    (ufile.name, str(save_path), fhash, 0, 0, doc.error,
                     __import__("datetime").datetime.now().isoformat()),
                )
            progress.progress((i + 1) / total)
            continue

        # Chunk
        try:
            chunks = chunk_pages(doc.pages, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
        except ValueError as exc:
            notification(f"Chunking error for {ufile.name}: {exc}", "error")
            progress.progress((i + 1) / total)
            continue

        if not chunks:
            notification(f"No text extracted from {ufile.name}", "warning")
            progress.progress((i + 1) / total)
            continue

        # Embed
        embedding_model.ensure_fitted([c.text for c in chunks])
        embeddings = embedding_model.encode([c.text for c in chunks])

        # Index
        added = vector_store.add_chunks(chunks, embeddings)

        # Persist document record
        now = __import__("datetime").datetime.now().isoformat()
        with transaction() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO documents "
                "(filename, file_path, file_hash, num_pages, num_chunks, chunk_size, chunk_overlap, "
                "embedding_model, status, indexed_at, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'indexed', ?, ?)",
                (ufile.name, str(save_path), fhash, doc.num_pages, len(chunks),
                 chunk_size, chunk_overlap, embedding_model.provider, now, now),
            )

        monitoring.record(
            component="ingestion",
            operation="index",
            model_name=embedding_model.provider,
            status="success",
            latency_ms=0.0,
            metadata={"document": ufile.name, "pages": doc.num_pages, "chunks": len(chunks)},
        )

        notification(f"Indexed {ufile.name}: {doc.num_pages} pages, {len(chunks)} chunks", "success")
        progress.progress((i + 1) / total)

    status.text("Done.")


def _render_document_list(vector_store: VectorStore, monitoring: Monitoring) -> None:
    _init_documents_table()
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM documents ORDER BY created_at DESC"
        ).fetchall()

    if not rows:
        notification("No documents indexed yet.", "info")
        return

    for r in rows:
        with st.expander(f"{r['filename']} — {r['status']} ({r['num_chunks']} chunks)", expanded=False):
            c1, c2, c3, c4 = st.columns(4)
            with c1:
                metric_card("Pages", r["num_pages"])
            with c2:
                metric_card("Chunks", r["num_chunks"])
            with c3:
                metric_card("Chunk size", r["chunk_size"] or "—")
            with c4:
                metric_card("Model", r["embedding_model"] or "—")

            st.caption(f"Path: {r['file_path']}")
            st.caption(f"Hash: {r['file_hash'][:16]}...  Indexed: {r['indexed_at'] or '—'}")
            if r["error_message"]:
                card("Error", r["error_message"], kind="error")

            dcol1, dcol2 = st.columns(2)
            with dcol1:
                if st.button(f"Delete {r['filename']}", key=f"del_doc_{r['id']}"):
                    _delete_document(r["id"], r["filename"], vector_store, monitoring)
                    st.rerun()
            with dcol2:
                if st.button(f"Re-index {r['filename']}", key=f"reindex_doc_{r['id']}"):
                    notification("Re-index: re-upload the file to re-index.", "info")


def _delete_document(doc_id, filename, vector_store, monitoring) -> None:
    # Remove from vector store
    try:
        vector_store.delete_document(filename)
    except Exception as exc:  # noqa: BLE001
        notification(f"Vector delete warning: {exc}", "warning")

    # Update DB record
    with transaction() as conn:
        conn.execute(
            "UPDATE documents SET status='deleted', indexed_at=NULL WHERE id = ?",
            (doc_id,),
        )
    monitoring.record(
        component="ingestion",
        operation="delete",
        model_name="",
        status="success",
        latency_ms=0.0,
        metadata={"document": filename},
    )
    notification(f"Deleted {filename} and its chunks.", "success")
