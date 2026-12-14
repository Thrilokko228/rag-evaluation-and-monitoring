"""Overview Dashboard (Section A)."""

from __future__ import annotations

import streamlit as st
import plotly.graph_objects as go

from backend.embeddings import EmbeddingModel
from backend.llm_service import OllamaService
from backend.monitoring import Monitoring
from backend.vector_store import VectorStore
from config import DEFAULT_LLM_MODEL, EMBEDDING_MODEL_NAME
from ui.helpers import card, header, metric_card, notification, pill


def render(
    vector_store: VectorStore,
    embedding_model: EmbeddingModel,
    llm_service: OllamaService,
    monitoring: Monitoring,
) -> None:
    header("RAG Evaluation and Monitoring", "Evaluate. Monitor. Improve. Overview Dashboard")

    # Status checks
    ollama_ok, ollama_err = llm_service.is_available()
    vs_count = vector_store.count

    # Top metrics row
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("Indexed Chunks", vs_count)
    with c2:
        metric_card("Embedding Model", EMBEDDING_MODEL_NAME)
    with c3:
        metric_card("LLM Model", DEFAULT_LLM_MODEL)
    with c4:
        metric_card("Vector DB", "ChromaDB" if vector_store.provider == "chromadb" else "Fallback")

    st.divider()

    # Health row
    col_a, col_b = st.columns(2)
    with col_a:
        st.subheader("System Health")
        stats = monitoring.get_stats()
        m1, m2, m3 = st.columns(3)
        with m1:
            metric_card("Total Requests", stats.get("total", 0))
        with m2:
            metric_card("Successful", stats.get("success", 0))
        with m3:
            metric_card("Failed", stats.get("failed", 0))
        status_pill = pill("Ollama: " + ("online" if ollama_ok else "offline"),
                           "success" if ollama_ok else "error")
        st.markdown(f"**Ollama connection:** {status_pill} "
                    f"{f'({ollama_err})' if ollama_err else ''}", unsafe_allow_html=True)
        vs_pill = pill("Vector store: " + vector_store.provider, "success")
        st.markdown(f"**Vector database:** {vs_pill} — {vs_count} chunks indexed")

    with col_b:
        st.subheader("Pipeline Health")
        healthy = ollama_ok and vs_count >= 0
        health_pill = pill("Healthy" if healthy else "Degraded",
                           "success" if healthy else "warning")
        st.markdown(f"**Pipeline status:** {health_pill}", unsafe_allow_html=True)
        if not ollama_ok:
            notification(
                "Ollama is unavailable. The app will use evidence-only fallback answers.",
                "warning",
            )
        if vs_count == 0:
            notification(
                "No documents indexed yet. Upload PDFs in the Knowledge Base section.",
                "info",
            )

    st.divider()

    # Simple health gauge chart
    st.subheader("Pipeline Health Gauge")
    health_score = 100 if healthy else (50 if ollama_ok else 20)
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=health_score,
        domain={"x": [0, 1], "y": [0, 1]},
        title={"text": "Pipeline Health"},
        gauge={
            "axis": {"range": [0, 100]},
            "bar": {"color": "#22d3ee"},
            "steps": [
                {"range": [0, 40], "color": "#ef444433"},
                {"range": [40, 75], "color": "#f59e0b33"},
                {"range": [75, 100], "color": "#22c55e33"},
            ],
        },
    ))
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e8eefb"),
        height=280,
        margin=dict(t=40, b=20, l=20, r=20),
    )
    st.plotly_chart(fig, use_container_width=True)

    # Recent errors
    st.subheader("Recent Errors")
    errors = monitoring.get_errors(limit=5)
    if errors:
        for e in errors:
            card(
                f"{e['component']} / {e['operation']}",
                f"{e.get('error_message','No details')} "
                f"(at {e['timestamp'][:16]})",
                kind="error",
            )
    else:
        notification("No recent errors.", "success")
