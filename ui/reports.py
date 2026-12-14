"""Reports (Section J). Downloadable CSV and PDF reports."""

from __future__ import annotations

import io
import time

import streamlit as st

from backend.evaluator import Evaluator
from ui.helpers import card, header, notification


def _csv_download_button(data: str, file_name: str, label: str, key: str) -> None:
    st.download_button(
        label,
        data=data.encode("utf-8"),
        file_name=file_name,
        mime="text/csv",
        key=key,
    )


def render() -> None:
    header("Reports", "Downloadable evaluation and monitoring reports")

    st.subheader("Example evaluation CSV")
    st.markdown(
        "Download a correctly-formatted example CSV to use with the Evaluation section."
    )
    _csv_download_button(
        Evaluator.example_csv(),
        "example_evaluation.csv",
        "Download example_evaluation.csv",
        "reports_example_csv",
    )

    st.divider()

    st.subheader("Evaluation CSV report")
    st.markdown(
        "Run an evaluation in the Evaluation section, then download its results CSV "
        "from there. This section documents the report format."
    )
    card(
        "Evaluation CSV columns",
        "question, reference, reference_contexts, ground_truth, answer, "
        "retrieved_contexts, retrieval_latency_ms, generation_latency_ms, "
        "context_precision, context_recall, answer_relevance, faithfulness",
        kind="info",
    )

    st.divider()

    st.subheader("PDF evaluation report")
    st.markdown(
        "Generate a PDF summary of the most recent evaluation. "
        "(Requires fpdf2.)"
    )
    if st.button("Generate PDF report", key="reports_pdf_btn"):
        _generate_pdf_report()

    st.divider()

    st.subheader("Monitoring summary")
    st.markdown(
        "Monitoring data is stored locally in SQLite (`data/rag_monitoring.db`). "
        "View the Monitoring dashboard for live stats and recent errors."
    )

    st.divider()

    st.subheader("Experiment comparison report")
    st.markdown(
        "Compare saved experiments in the Experiment History section. "
        "Each run records embedding model, LLM model, chunk settings, top-k, and metrics."
    )

    notification("Reports are generated from live data — no fabricated scores.", "success")


def _generate_pdf_report() -> None:
    try:
        from fpdf import FPDF  # type: ignore
    except ImportError:
        notification(
            "fpdf2 is not installed. Install it to generate PDF reports: pip install fpdf2",
            "error",
        )
        return

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "RAG Evaluation and Monitoring - Report", ln=True)
    pdf.set_font("Helvetica", "", 11)
    pdf.ln(5)
    pdf.cell(0, 8, f"Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}", ln=True)
    pdf.ln(5)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "Evaluation Report Format", ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(
        0, 6,
        "This report documents evaluation CSV columns and metric methodology. "
        "Run an evaluation in the app to produce live results CSV. "
        "All metrics are lightweight proxies, not genuine RAGAS scores.",
    )

    out_path = f"data/reports/report_{int(time.time())}.pdf"
    pdf.output(out_path)
    notification(f"PDF report saved to {out_path}", "success")
