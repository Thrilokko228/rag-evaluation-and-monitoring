"""Experiment history management: save/compare evaluation runs."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from database.db import get_connection, transaction
from database.models import init_schema


class ExperimentManager:
    def __init__(self, db_path=None) -> None:
        self.db_path = db_path
        self._schema_initialized = False

    def _ensure_schema(self) -> None:
        if self._schema_initialized:
            return
        with transaction(self.db_path) as conn:
            init_schema(conn)
        self._schema_initialized = True

    def save_experiment(
        self,
        experiment_id: str,
        dataset_name: str,
        num_questions: int,
        embedding_model: str,
        llm_model: str,
        chunk_size: int,
        chunk_overlap: int,
        top_k: int,
        metrics: dict,
    ) -> str:
        self._ensure_schema()
        import json

        now = datetime.now(timezone.utc).isoformat()
        with transaction(self.db_path) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO experiments
                (experiment_id, timestamp, dataset_name, num_questions,
                 embedding_model, llm_model, chunk_size, chunk_overlap,
                 top_k, metrics, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    experiment_id,
                    now,
                    dataset_name,
                    int(num_questions),
                    embedding_model,
                    llm_model,
                    chunk_size,
                    chunk_overlap,
                    top_k,
                    json.dumps(metrics),
                    now,
                ),
            )
        return experiment_id

    def list_experiments(self) -> list[dict]:
        self._ensure_schema()
        with transaction(self.db_path) as conn:
            rows = conn.execute(
                """
                SELECT * FROM experiments ORDER BY timestamp DESC
                """
            ).fetchall()
        return [dict(r) for r in rows]

    def get_experiment(self, experiment_id: str) -> Optional[dict]:
        self._ensure_schema()
        with transaction(self.db_path) as conn:
            row = conn.execute(
                "SELECT * FROM experiments WHERE experiment_id = ?",
                (experiment_id,),
            ).fetchone()
        return dict(row) if row else None

    def delete_experiment(self, experiment_id: str) -> bool:
        self._ensure_schema()
        with transaction(self.db_path) as conn:
            cur = conn.execute(
                "DELETE FROM experiments WHERE experiment_id = ?",
                (experiment_id,),
            )
        return cur.rowcount > 0

    def compare(self, experiment_ids: list[str]) -> list[dict]:
        out = []
        for eid in experiment_ids:
            exp = self.get_experiment(eid)
            if exp:
                out.append(exp)
        return out
