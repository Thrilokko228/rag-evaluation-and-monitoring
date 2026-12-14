"""Configuration for RAG Evaluation and Monitoring."""

from __future__ import annotations

import os
from pathlib import Path

# ---------------------------------------------------------------------------
# Project paths
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("RAG_DATA_DIR", str(BASE_DIR / "data"))).expanduser()
DOCUMENTS_DIR = DATA_DIR / "documents"
VECTOR_STORE_DIR = DATA_DIR / "vector_store"
UPLOADS_DIR = DATA_DIR / "uploads"
REPORTS_DIR = DATA_DIR / "reports"

# Ensure directories exist
for _d in (DATA_DIR, DOCUMENTS_DIR, VECTOR_STORE_DIR, UPLOADS_DIR, REPORTS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# Database
SQLITE_DB_PATH = DATA_DIR / "rag_monitoring.db"

# ---------------------------------------------------------------------------
# LLM (Ollama)
# ---------------------------------------------------------------------------
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
DEFAULT_LLM_MODEL = os.getenv("DEFAULT_LLM_MODEL", "qwen2.5:3b")
OLLAMA_REQUEST_TIMEOUT = float(os.getenv("OLLAMA_REQUEST_TIMEOUT", "120"))
OLLAMA_CONNECT_TIMEOUT = float(os.getenv("OLLAMA_CONNECT_TIMEOUT", "10"))

# ---------------------------------------------------------------------------
# Embeddings
# ---------------------------------------------------------------------------
# Prefer a lightweight embedding model. Default to sentence-transformers model;
# TF-IDF fallback is used when dependencies/model are unavailable.
EMBEDDING_MODEL_NAME = os.getenv("EMBEDDING_MODEL_NAME", "all-MiniLM-L6-v2")
EMBEDDING_DEVICE = os.getenv("EMBEDDING_DEVICE", "cpu")  # cpu|cuda
EMBEDDING_CACHE_DIR = os.getenv("EMBEDDING_CACHE_DIR", str(BASE_DIR / ".cache" / "embeddings"))
EMBEDDING_BATCH_SIZE = int(os.getenv("EMBEDDING_BATCH_SIZE", "32"))

# ---------------------------------------------------------------------------
# Vector store
# ---------------------------------------------------------------------------
VECTOR_DB_PROVIDER = os.getenv("VECTOR_DB_PROVIDER", "chromadb")  # chromadb|faiss
CHROMA_COLLECTION_NAME = os.getenv("CHROMA_COLLECTION_NAME", "rag_documents")
CHROMA_PERSIST_DIR = str(VECTOR_STORE_DIR / "chroma")

# ---------------------------------------------------------------------------
# Chunking
# ---------------------------------------------------------------------------
DEFAULT_CHUNK_SIZE = int(os.getenv("DEFAULT_CHUNK_SIZE", "500"))
DEFAULT_CHUNK_OVERLAP = int(os.getenv("DEFAULT_CHUNK_OVERLAP", "50"))

# ---------------------------------------------------------------------------
# Retrieval
# ---------------------------------------------------------------------------
DEFAULT_TOP_K = int(os.getenv("DEFAULT_TOP_K", "5"))
SIMILARITY_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", "0.25"))

# ---------------------------------------------------------------------------
# Evaluation
# ---------------------------------------------------------------------------
EVALUATION_LLM_JUDGE = os.getenv("EVALUATION_LLM_JUDGE", "true").lower() == "true"

# ---------------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------------
APP_TITLE = "RAG Evaluation and Monitoring"
APP_SUBTITLE = "Evaluate. Monitor. Improve."
PAGE_ICON = "📚"

# ---------------------------------------------------------------------------
# Monitoring
# ---------------------------------------------------------------------------
MONITORING_ENABLED = os.getenv("MONITORING_ENABLED", "true").lower() == "true"

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def ensure_dirs() -> None:
    for _d in (DATA_DIR, DOCUMENTS_DIR, VECTOR_STORE_DIR, UPLOADS_DIR, REPORTS_DIR):
        _d.mkdir(parents=True, exist_ok=True)
