"""LLMOps / RAGOps Monitoring (Sections G & H)."""

from __future__ import annotations

import streamlit as st
import plotly.graph_objects as go

from backend.monitoring import Monitoring
from backend.vector_store import VectorStore
from ui.helpers import card, header, metric_card, notification, pill


def render(
    vector_store: VectorStore,
    monitoring: Monitoring,
) -> None:
    header("LLMOps & RAGOps Monitoring", "Model performance and pipeline health")

    stats = monitoring.get_stats()
    errors = monitoring.get_errors(limit=10)

    # Top metrics
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("Total requests", stats.get("total", 0))
    with c2:
        metric_card("Successful", stats.get("success", 0))
    with c3:
        metric_card("Failed", stats.get("failed", 0))
    with c4:
        metric_card("Avg latency (ms)", f"{stats.get('avg_latency_ms',0):.1f}")

    st.divider()

    # Pipeline health
    st.subheader("Pipeline Health")
    healthy = stats.get("failed", 0) == 0
    hpill = pill("Healthy" if healthy else "Degraded",
                 "success" if healthy else "warning")
    st.markdown(f"**Status:** {hpill}", unsafe_allow_html=True)

    col_l, col_r = st.columns(2)
    with col_l:
        # Latency trend (mock from records since we don't store time series easily)
        recent = monitoring.get_recent(limit=50)
        if recent:
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=[r["timestamp"][:16] for r in recent][::-1],
                y=[r["latency_ms"] for r in recent][::-1],
                mode="lines+markers",
                name="Latency (ms)",
                line=dict(color="#22d3ee"),
            ))
            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#e8eefb"),
                height=300,
                margin=dict(t=20, b=20, l=20, r=20),
                xaxis_title="Time",
                yaxis_title="Latency (ms)",
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            notification("No monitoring data yet. Run some queries to populate.", "info")

    with col_r:
        st.subheader("Component breakdown")
        comps = {}
        for r in recent:
            key = f"{r['component']}/{r['operation']}"
            comps[key] = comps.get(key, 0) + 1
        if comps:
            for k, v in comps.items():
                st.markdown(f"• {k}: {v}")
        else:
            st.caption("No data")

    st.divider()

    # RAGOps ingestion status
    st.subheader("Document Ingestion Status (RAGOps)")
    from database.db import get_connection
    try:
        with get_connection() as conn:
            docs = conn.execute(
                "SELECT status, COUNT(*) as c FROM documents GROUP BY status"
            ).fetchall()
    except Exception:
        docs = []
    if docs:
        for d in docs:
            st.markdown(f"• {d['status']}: {d['c']} document(s)")
    else:
        st.caption("No documents tracked yet.")

    st.divider()

    # Recent errors
    st.subheader("Recent Errors")
    if errors:
        for e in errors:
            card(
                f"{e['component']} / {e['operation']}",
                f"{e.get('error_message','No details')} "
                f"(model: {e['model_name'] or '—'}, {e['timestamp'][:16]})",
                kind="error",
            )
    else:
        notification("No recent errors.", "success")
