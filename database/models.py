"""SQL schema definitions for monitoring, experiments, and document tracking."""

from __future__ import annotations

SCHEMA_STATEMENTS = [
    # ------------------------------------------------------------------
    # Monitoring records (LLM / RAG pipeline calls)
    # ------------------------------------------------------------------
    """
    CREATE TABLE IF NOT EXISTS monitoring_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT NOT NULL,
        component TEXT NOT NULL,            -- 'llm' | 'retrieval' | 'embedding' | 'ingestion'
        operation TEXT NOT NULL,            -- e.g. 'generate', 'embed', 'index', 'retrieve'
        model_name TEXT,
        status TEXT NOT NULL,               -- 'success' | 'failure' | 'empty'
        latency_ms REAL NOT NULL,
        tokens_in INTEGER,
        tokens_out INTEGER,
        error_message TEXT,
        request_id TEXT,
        metadata TEXT                       -- JSON blob
    )
    """,
    # Index on commonly filtered columns
    """
    CREATE INDEX IF NOT EXISTS idx_monitoring_timestamp
        ON monitoring_records(timestamp)
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_monitoring_component
        ON monitoring_records(component, status)
    """,
    # ------------------------------------------------------------------
    # Document tracking (RAGOps ingestion history)
    # ------------------------------------------------------------------
    """
    CREATE TABLE IF NOT EXISTS documents (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        filename TEXT NOT NULL,
        file_path TEXT NOT NULL,
        file_hash TEXT NOT NULL UNIQUE,
        num_pages INTEGER NOT NULL DEFAULT 0,
        num_chunks INTEGER NOT NULL DEFAULT 0,
        chunk_size INTEGER,
        chunk_overlap INTEGER,
        embedding_model TEXT,
        status TEXT NOT NULL DEFAULT 'pending',  -- pending|indexed|failed|deleted
        indexed_at TEXT,
        error_message TEXT,
        created_at TEXT NOT NULL
    )
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_documents_filename
        ON documents(filename)
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_documents_status
        ON documents(status)
    """,
    # ------------------------------------------------------------------
    # Experiment history
    # ------------------------------------------------------------------
    """
    CREATE TABLE IF NOT EXISTS experiments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        experiment_id TEXT NOT NULL UNIQUE,
        timestamp TEXT NOT NULL,
        dataset_name TEXT NOT NULL,
        num_questions INTEGER NOT NULL DEFAULT 0,
        embedding_model TEXT NOT NULL,
        llm_model TEXT NOT NULL,
        chunk_size INTEGER,
        chunk_overlap INTEGER,
        top_k INTEGER,
        metrics TEXT,                        -- JSON blob of metric results
        created_at TEXT NOT NULL
    )
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_experiments_timestamp
        ON experiments(timestamp)
    """,
    # ------------------------------------------------------------------
    # RAGOps pipeline events
    # ------------------------------------------------------------------
    """
    CREATE TABLE IF NOT EXISTS pipeline_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT NOT NULL,
        stage TEXT NOT NULL,                -- ingest|chunk|embed|index|retrieve|evaluate
        status TEXT NOT NULL,               -- success|failure|empty|skipped
        message TEXT,
        document_id INTEGER,
        latency_ms REAL,
        metadata TEXT
    )
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_pipeline_events_stage
        ON pipeline_events(stage, timestamp)
    """,
]


def init_schema(conn) -> None:
    """Create all tables if they don't exist."""
    for stmt in SCHEMA_STATEMENTS:
        conn.execute(stmt)
    conn.commit()


__all__ = ["SCHEMA_STATEMENTS", "init_schema"]
