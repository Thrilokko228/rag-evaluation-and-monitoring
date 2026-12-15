"""FastAPI bridge for the existing local-first RAG pipeline.

Run: uvicorn api:app --host 127.0.0.1 --port 8010
Expose remotely only through an authenticated private Tailscale Serve route.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import tempfile
import threading
import time
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, File, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from backend.chunking import chunk_pages
from backend.embeddings import EmbeddingModel
from backend.evaluator import Evaluator
from backend.llm_service import OllamaService
from backend.monitoring import Monitoring
from backend.pdf_processor import extract_pdf
from backend.rag_pipeline import RAGPipeline
from backend.retrieval import Retriever
from backend.vector_store import VectorStore
from backend.upload_security import inspect_pdf_upload
from config import DATA_DIR, DEFAULT_CHUNK_OVERLAP, DEFAULT_CHUNK_SIZE, DEFAULT_TOP_K

APP_VERSION = "1.0.0"
MAX_UPLOAD_BYTES = int(os.getenv("RAG_MAX_UPLOAD_BYTES", str(20 * 1024 * 1024)))
MAX_PDF_PAGES = int(os.getenv("RAG_MAX_PDF_PAGES", "500"))
API_KEY = os.getenv("RAG_API_KEY", "").strip()
ALLOWED_ORIGINS = [
    item.strip()
    for item in os.getenv(
        "RAG_CORS_ORIGINS",
        "https://thrilokkotapati-rag-evaluation.static.hf.space,https://huggingface.co",
    ).split(",")
    if item.strip()
]

app = FastAPI(title="RAG Evaluation API", version=APP_VERSION)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

_lock = threading.RLock()
_embedding: EmbeddingModel | None = None
_store: VectorStore | None = None
_llm: OllamaService | None = None
_monitoring: Monitoring | None = None
_pipeline: RAGPipeline | None = None
_documents_file = DATA_DIR / "api_documents.json"


class ChatRequest(BaseModel):
    question: str = Field(min_length=2, max_length=4000)
    top_k: int = Field(default=DEFAULT_TOP_K, ge=1, le=20)


class EvaluateRequest(BaseModel):
    csv_text: str = Field(min_length=10, max_length=2_000_000)
    dataset_name: str = Field(default="uploaded-dataset", max_length=120)


def authorize(authorization: str | None = Header(default=None)) -> None:
    # Tailscale Serve already provides tailnet identity/access control.
    # Set RAG_API_KEY as an additional shared-secret layer if desired.
    if API_KEY:
        supplied = (authorization or "").removeprefix("Bearer ").strip()
        if not supplied or not hmac.compare_digest(supplied, API_KEY):
            raise HTTPException(status_code=401, detail="Invalid or missing API key")


def _components():
    global _embedding, _store, _llm, _monitoring, _pipeline
    with _lock:
        if _pipeline is None:
            _embedding = EmbeddingModel()
            _store = VectorStore(embedding_model=_embedding)
            _store.initialize()
            _llm = OllamaService()
            _monitoring = Monitoring()
            _monitoring.record(component="system", operation="api_start", status="success", metadata={"version": APP_VERSION})
            _pipeline = RAGPipeline(
                vector_store=_store,
                embedding_model=_embedding,
                llm_service=_llm,
                retriever=Retriever(_store, _embedding, top_k=DEFAULT_TOP_K),
                monitoring=_monitoring,
                top_k=DEFAULT_TOP_K,
            )
        return _embedding, _store, _llm, _monitoring, _pipeline


def _load_documents() -> list[dict]:
    try:
        return json.loads(_documents_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []


def _save_documents(rows: list[dict]) -> None:
    _documents_file.parent.mkdir(parents=True, exist_ok=True)
    tmp = _documents_file.with_suffix(".tmp")
    tmp.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(_documents_file)


@app.get("/")
def root():
    return {"name": "RAG Evaluation API", "version": APP_VERSION, "docs": "/docs"}


@app.get("/health")
def health():
    # Keep liveness lightweight; model loading belongs in normal requests.
    return {"status": "ok", "api": "online", "version": APP_VERSION}


@app.get("/ready", dependencies=[Depends(authorize)])
def readiness():
    try:
        embedding, store, llm, _, _ = _components()
        ollama_ok, ollama_error = llm.is_available()
        return {
            "status": "ready" if ollama_ok else "degraded",
            "api": "online",
            "ollama": {"status": "online" if ollama_ok else "offline",
                       "model": llm.default_model,
                       "error": None if ollama_ok else str(ollama_error)},
            "vector_store": {"provider": store.provider, "chunks": store.count},
            "embeddings": embedding.provider,
            "monitoring": "sqlite",
        }
    except Exception as exc:
        return JSONResponse(status_code=503, content={"status": "degraded", "api": "online", "error": str(exc)})


@app.post("/api/documents", dependencies=[Depends(authorize)])
async def upload_document(file: UploadFile = File(...)):
    # Read at most limit + 1 bytes so an oversized upload is rejected
    # without buffering an arbitrarily large request body in memory.
    raw = await file.read(MAX_UPLOAD_BYTES + 1)
    try:
        inspection = inspect_pdf_upload(
            raw, file.filename or "", max_bytes=MAX_UPLOAD_BYTES,
            max_pages=MAX_PDF_PAGES,
        )
    except ValueError as exc:
        status = 413 if "exceeds" in str(exc).lower() else 400
        raise HTTPException(status_code=status, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    safe_filename = inspection.filename
    digest = inspection.sha256
    with _lock:
        rows = _load_documents()
        if any(row.get("sha256") == digest for row in rows):
            return {"status": "duplicate", "message": "This exact PDF is already indexed.",
                    "document": next(row for row in rows if row.get("sha256") == digest)}

        suffix = ".pdf"
        fd, temp_name = tempfile.mkstemp(prefix="rag-upload-", suffix=suffix, dir=str(DATA_DIR))
        os.close(fd)
        temp_path = Path(temp_name)
        started = time.perf_counter()
        try:
            temp_path.write_bytes(raw)
            document = extract_pdf(temp_path)
            if not document.success:
                raise HTTPException(status_code=422, detail=document.error or "PDF extraction failed.")
            pages = [
                type(page)(page_number=page.page_number, text=page.text,
                           document_name=safe_filename,
                           document_path=str(DATA_DIR / "documents" / safe_filename))
                for page in document.pages
            ]
            chunks = chunk_pages(pages, DEFAULT_CHUNK_SIZE, DEFAULT_CHUNK_OVERLAP)
            if not chunks:
                raise HTTPException(status_code=422, detail="No extractable text found. Scanned PDFs need OCR.")
            embedding, store, _, monitoring, _ = _components()
            vectors = embedding.encode([chunk.text for chunk in chunks])
            count = store.add_chunks(chunks, vectors)
            elapsed = (time.perf_counter() - started) * 1000
            record = {
                "filename": safe_filename, "sha256": digest,
                "pages": document.num_pages, "characters": document.total_chars,
                "chunks": count, "indexed_at": time.time(), "status": "indexed",
                "antivirus": inspection.antivirus, "security_validation": "passed",
            }
            rows.append(record)
            _save_documents(rows)
            monitoring.record(component="ingestion", operation="index_pdf",
                              model_name=embedding.provider, status="success",
                              latency_ms=elapsed, metadata=record)
            return {"status": "indexed", "document": record, "latency_ms": round(elapsed, 2)}
        finally:
            temp_path.unlink(missing_ok=True)


@app.get("/api/documents", dependencies=[Depends(authorize)])
def list_documents():
    return {"documents": [row for row in _load_documents() if row.get("status") != "deleted"]}


@app.delete("/api/documents/{filename}", dependencies=[Depends(authorize)])
def delete_document(filename: str):
    """Remove one indexed PDF and all of its retrieved chunks."""
    if not filename or Path(filename).name != filename or not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Provide the exact indexed PDF filename.")
    with _lock:
        rows = _load_documents()
        record = next((row for row in rows if row.get("filename") == filename and row.get("status") != "deleted"), None)
        if record is None:
            raise HTTPException(status_code=404, detail="Indexed document not found.")
        _, store, _, monitoring, _ = _components()
        try:
            deleted_chunks = store.delete_document(filename)
        except Exception as exc:
            monitoring.record(component="ingestion", operation="delete_pdf", status="failure",
                              error_message=str(exc), metadata={"filename": filename})
            raise HTTPException(status_code=500, detail="Could not remove document chunks.") from exc
        rows = [row for row in rows if row.get("filename") != filename]
        _save_documents(rows)
        monitoring.record(component="ingestion", operation="delete_pdf", status="success",
                          metadata={"filename": filename, "deleted_chunks": deleted_chunks})
        return {"status": "deleted", "filename": filename, "deleted_chunks": deleted_chunks}


@app.post("/api/chat", dependencies=[Depends(authorize)])
def chat(request: ChatRequest):
    _, store, llm, monitoring, pipeline = _components()
    if store.count == 0:
        raise HTTPException(status_code=409, detail="Upload and index a PDF before asking questions.")
    started = time.perf_counter()
    try:
        result = pipeline.ask(request.question, top_k=request.top_k)
        monitoring.record(component="pipeline", operation="chat", model_name=llm.default_model,
                          status="success", latency_ms=result.pipeline_latency_ms,
                          metadata={"question": request.question, "top_k": request.top_k})
        return {
            "answer": result.answer,
            "grounded": result.grounded,
            "sources": result.sources,
            "retrieval_latency_ms": result.retrieval.execution_time_ms,
            "generation_latency_ms": result.generation.latency_ms,
            "pipeline_latency_ms": round((time.perf_counter() - started) * 1000, 2),
            "model": result.generation.model,
            "provider": result.generation.provider,
            "generation_success": result.generation.success,
        }
    except Exception as exc:
        monitoring.record(component="pipeline", operation="chat", model_name=llm.default_model,
                          status="failure", latency_ms=(time.perf_counter()-started)*1000,
                          error_message=str(exc))
        raise HTTPException(status_code=500, detail=f"RAG request failed: {exc}") from exc


@app.post("/api/evaluate", dependencies=[Depends(authorize)])
def evaluate(request: EvaluateRequest):
    import csv
    import io
    embedding, store, llm, _, _ = _components()
    rows = list(csv.DictReader(io.StringIO(request.csv_text)))
    if not rows or not {"question", "reference"}.issubset(set(rows[0])):
        raise HTTPException(status_code=400, detail="CSV must contain question and reference columns.")
    if store.count == 0:
        raise HTTPException(status_code=409, detail="Index at least one PDF before evaluation.")
    evaluator = Evaluator(store, embedding, llm, top_k=DEFAULT_TOP_K)
    result = evaluator.run(rows, dataset_name=request.dataset_name)
    return {
        "dataset_name": result.dataset_name, "num_questions": result.num_questions,
        "averages": result.averages,
        "rows": [row.__dict__ for row in result.rows],
        "metric_note": "These are documented lightweight proxy metrics, not official RAGAS scores.",
    }


@app.get("/api/monitoring", dependencies=[Depends(authorize)])
def monitoring():
    _, store, llm, monitor, _ = _components()
    ollama_ok, _ = llm.is_available()
    return {
        "stats": monitor.get_stats(),
        "recent": monitor.get_recent(50),
        "errors": monitor.get_errors(20),
        "pipeline": {"indexed_chunks": store.count, "vector_store": store.provider,
                     "ollama_online": ollama_ok, "model": llm.default_model},
    }
