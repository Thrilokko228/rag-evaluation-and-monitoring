"""LLMOps / RAGOps monitoring persistence in SQLite."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from database.db import get_connection, transaction
from database.models import init_schema


class Monitoring:
    """Records pipeline/monitoring events to SQLite."""

    def __init__(self, db_path=None) -> None:
        self.db_path = db_path
        # Ensure schema exists lazily on first write
        self._schema_initialized = False

    def _ensure_schema(self) -> None:
        if self._schema_initialized:
            return
        with transaction(self.db_path) as conn:
            init_schema(conn)
        self._schema_initialized = True

    # ------------------------------------------------------------------
    # Core record
    # ------------------------------------------------------------------
    def record(
        self,
        component: str,
        operation: str,
        model_name: Optional[str] = None,
        status: str = "success",
        latency_ms: float = 0.0,
        tokens_in: Optional[int] = None,
        tokens_out: Optional[int] = None,
        error_message: Optional[str] = None,
        request_id: Optional[str] = None,
        metadata: Optional[dict] = None,
    ) -> int:
        """Insert a monitoring record. Returns row id."""
        self._ensure_schema()
        import json

        now = datetime.now(timezone.utc).isoformat()
        with transaction(self.db_path) as conn:
            cur = conn.execute(
                """
                INSERT INTO monitoring_records
                (timestamp, component, operation, model_name, status, latency_ms,
                 tokens_in, tokens_out, error_message, request_id, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    now,
                    component,
                    operation,
                    model_name,
                    status,
                    float(latency_ms),
                    tokens_in,
                    tokens_out,
                    error_message,
                    request_id,
                    json.dumps(metadata or {}),
                ),
            )
            return cur.lastrowid

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------
    def get_recent(self, limit: int = 50) -> list[dict]:
        with transaction(self.db_path) as conn:
            rows = conn.execute(
                """
                SELECT * FROM monitoring_records
                ORDER BY timestamp DESC LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def get_stats(self) -> dict:
        with transaction(self.db_path) as conn:
            total = conn.execute(
                "SELECT COUNT(*) FROM monitoring_records"
            ).fetchone()[0]
            success = conn.execute(
                "SELECT COUNT(*) FROM monitoring_records WHERE status='success'"
            ).fetchone()[0]
            failed = conn.execute(
                "SELECT COUNT(*) FROM monitoring_records WHERE status='failure'"
            ).fetchone()[0]
            empty = conn.execute(
                "SELECT COUNT(*) FROM monitoring_records WHERE status='empty'"
            ).fetchone()[0]
            avg_latency = conn.execute(
                "SELECT AVG(latency_ms) FROM monitoring_records"
            ).fetchone()[0] or 0.0
        return {
            "total": total,
            "success": success,
            "failed": failed,
            "empty": empty,
            "avg_latency_ms": round(avg_latency, 2),
        }

    def get_errors(self, limit: int = 20) -> list[dict]:
        with transaction(self.db_path) as conn:
            rows = conn.execute(
                """
                SELECT * FROM monitoring_records
                WHERE status='failure'
                ORDER BY timestamp DESC LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    # Convenience aliases used by UI modules
    record_llm_call = record
    record_retrieval = record
    record_embedding = record
    record_ingestion = record
