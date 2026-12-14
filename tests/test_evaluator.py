"""Tests for evaluator."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from backend.evaluator import Evaluator


def test_example_csv_has_required_columns():
    csv_text = Evaluator.example_csv()
    rows = Evaluator.load_csv(csv_text.encode("utf-8"))
    assert len(rows) > 0
    assert "question" in rows[0]
    assert "reference" in rows[0]


def test_load_csv_utf8_sig():
    data = "\ufeffquestion,reference\nWhat is AI?,Artificial intelligence\n"
    rows = Evaluator.load_csv(data.encode("utf-8-sig"))
    assert len(rows) == 1
    assert rows[0]["question"] == "What is AI?"


def test_load_csv_missing_columns():
    try:
        Evaluator.load_csv(b"name,age\nAlice,30\n")
        assert False, "Should have raised ValueError"
    except ValueError as exc:
        assert "question" in str(exc)


def test_load_csv_empty():
    try:
        Evaluator.load_csv(b"")
        assert False, "Should have raised ValueError"
    except ValueError:
        pass


def test_evaluator_averages_empty():
    ev = Evaluator.__new__(Evaluator)
    avg = ev._averages([])
    assert avg == {}
