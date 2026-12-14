"""Tests for monitoring persistence."""

import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from backend.monitoring import Monitoring


def test_monitoring_record_and_stats(tmp_path):
    db = tmp_path / "test.db"
    mon = Monitoring(db_path=str(db))

    mon.record(component="llm", operation="generate", model_name="qwen2.5:3b",
               status="success", latency_ms=120.5, tokens_in=10, tokens_out=20)
    mon.record(component="retrieval", operation="retrieve", model_name="tfidf",
               status="failure", latency_ms=10.0, error_message="boom")

    stats = mon.get_stats()
    assert stats["total"] == 2
    assert stats["success"] == 1
    assert stats["failed"] == 1

    errors = mon.get_errors()
    assert len(errors) == 1
    assert errors[0]["error_message"] == "boom"

    recent = mon.get_recent(limit=5)
    assert len(recent) == 2
