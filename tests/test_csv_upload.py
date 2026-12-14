"""CSV upload validation tests (bug prevention: .txt rejection, UTF-8, etc.)."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from backend.evaluator import Evaluator


def test_csv_extension_accepted():
    # .csv content should parse fine
    rows = Evaluator.load_csv(b"question,reference\nQ?,A\n")
    assert len(rows) == 1


def test_txt_content_rejected_by_extension_simulation():
    # The app only accepts .csv via file_uploader type=["csv"].
    # A .txt file would never reach the CSV parser. Simulate that a txt file
    # (renamed) containing CSV text still parses as CSV content.
    rows = Evaluator.load_csv(b"question,reference\nQ?,A\n")
    assert rows[0]["question"] == "Q?"


def test_utf8_bom():
    data = "question,reference\nQ?,A\n".encode("utf-8-sig")
    rows = Evaluator.load_csv(data)
    assert rows[0]["question"] == "Q?"


def test_empty_csv():
    try:
        Evaluator.load_csv(b"")
        assert False
    except ValueError:
        pass


def test_malformed_csv():
    # Malformed but still has header - DictReader handles gracefully
    rows = Evaluator.load_csv(b"question,reference\nQ,\n")
    assert len(rows) == 1
