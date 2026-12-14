"""Retrieval Inspector (Section D)."""

from __future__ import annotations

import streamlit as st

from backend.embeddings import EmbeddingModel
from backend.monitoring import Monitoring
from backend.retrieval import Retriever
from backend.vector_store import VectorStore
from ui.helpers import card, header, notification, pill


def render(
    vector_store: VectorStore,
    embedding_model: EmbeddingModel,
    monitoring: Monitoring,
) -> None:
    header("Retrieval Inspector", "Inspect retrieved chunks, similarity, and timing")

    if vector_store.count == 0:
        notification("No documents indexed yet. Upload and index PDFs first.", "info")
        return

    c1, c2 = st.columns([3, 1])
    with c1:
        query = st.text_input("Enter a query to inspect retrieval", key="inspect_query")
    with c2:
        top_k = st.slider("Top-k", 1, 20, 5, key="inspect_top_k")

    if st.button("Retrieve", key="inspect_retrieve") and query.strip():
        retriever = Retriever(vector_store, embedding_model, top_k=top_k)
        with st.spinner("Retrieving..."):
            try:
                response = retriever.retrieve(query)
            except Exception as exc:  # noqa: BLE001
                notification(f"Retrieval error: {exc}", "error")
                return

        # Record monitoring
        monitoring.record(
            component="retrieval",
            operation="inspect",
            model_name=embedding_model.provider,
            status="empty" if response.empty else "success",
            latency_ms=response.execution_time_ms,
            metadata={"query": query, "top_k": top_k, "num_results": len(response.results)},
        )

        st.subheader("Results")
        meta_col1, meta_col2, meta_col3 = st.columns(3)
        with meta_col1:
            st.metric("Query", query)
        with meta_col2:
            st.metric("Execution time", f"{response.execution_time_ms:.1f} ms")
        with meta_col3:
            st.metric("Results returned", len(response.results))

        st.markdown(
            f"**Embedding model:** {pill(response.embedding_model, 'info')}  "
            f"**Top-k:** {response.top_k}",
            unsafe_allow_html=True,
        )

        if response.empty:
            notification("No chunks retrieved. Try a different query or lower the threshold.", "warning")
        else:
            for r in response.results:
                with st.expander(
                    f"#{r.rank} • {r.document_name} — Page {r.page_number} • "
                    f"similarity {r.similarity:.3f}",
                    expanded=(r.rank == 1),
                ):
                    st.markdown(f"**Document:** {r.document_name}")
                    st.markdown(f"**Page:** {r.page_number}")
                    st.markdown(f"**Chunk index:** {r.chunk_index}")
                    st.markdown(f"**Similarity:** {r.similarity:.4f}")
                    st.markdown(f"**Rank:** {r.rank}")
                    st.text_area(
                        "Chunk text",
                        value=r.text,
                        height=160,
                        key=f"inspect_chunk_{r.rank}_{r.chunk_id}",
                        label_visibility="collapsed",
                    )
