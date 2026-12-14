"""PDF Chatbot (Section C)."""

from __future__ import annotations

import streamlit as st

from backend.embeddings import EmbeddingModel
from backend.llm_service import OllamaService
from backend.monitoring import Monitoring
from backend.rag_pipeline import RAGPipeline
from backend.vector_store import VectorStore
from ui.helpers import card, header, notification, pill


def render(
    vector_store: VectorStore,
    embedding_model: EmbeddingModel,
    llm_service: OllamaService,
    monitoring: Monitoring,
) -> None:
    header("PDF Chatbot", "Ask questions about your uploaded documents")

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []  # list of dicts

    # Controls
    c1, c2, c3 = st.columns([2, 1, 1])
    with c1:
        top_k = st.slider("Top-k retrieved chunks", 1, 10, 5, key="chat_top_k")
    with c2:
        if st.button("Clear conversation", key="chat_clear"):
            st.session_state.chat_history = []
            st.rerun()
    with c3:
        if st.button("Refresh status", key="chat_refresh"):
            st.rerun()

    ollama_ok, ollama_err = llm_service.is_available()
    if not ollama_ok:
        notification(
            "Ollama unavailable — using evidence-only fallback answers. " +
            (f"({ollama_err})" if ollama_err else ""),
            "warning",
        )

    if vector_store.count == 0:
        notification("No documents indexed. Upload PDFs in the Knowledge Base first.", "info")

    # Chat input
    question = st.text_input("Ask a question about your documents", key="chat_question")

    if st.button("Ask", key="chat_ask") and question.strip():
        pipeline = RAGPipeline(
            vector_store=vector_store,
            embedding_model=embedding_model,
            llm_service=llm_service,
            monitoring=monitoring,
            top_k=top_k,
        )
        with st.spinner("Retrieving and generating answer..."):
            try:
                response = pipeline.ask(question)
            except Exception as exc:  # noqa: BLE001
                notification(f"Error: {exc}", "error")
                return

        # Save to history
        st.session_state.chat_history.append({
            "question": question,
            "answer": response.answer,
            "sources": response.sources,
            "grounded": response.grounded,
            "retrieval_ms": response.retrieval.execution_time_ms,
            "gen_ms": response.generation.latency_ms,
            "provider": response.generation.provider,
        })
        st.rerun()

    # Display history
    st.divider()
    st.subheader("Conversation History")
    if not st.session_state.chat_history:
        notification("No conversation yet. Ask a question above.", "info")
    else:
        for i, turn in enumerate(reversed(st.session_state.chat_history)):
            idx = len(st.session_state.chat_history) - i
            with st.container():
                card(
                    f"Q{idx}: {turn['question']}",
                    "",
                    kind="info",
                )
                st.markdown(f"**Answer:** {turn['answer']}")
                meta = (
                    f"{pill(turn['provider'], 'info' if turn['provider']=='ollama' else 'warn')} "
                    f"• retrieval {turn['retrieval_ms']:.0f}ms • "
                    f"generation {turn['gen_ms']:.0f}ms • "
                    f"{'grounded' if turn['grounded'] else 'no evidence'}"
                )
                st.markdown(meta, unsafe_allow_html=True)

                with st.expander(f"View {len(turn['sources'])} source(s)", expanded=False):
                    for s in turn["sources"]:
                        st.markdown(
                            f"**[{s['rank']}]** {s['document_name']} — Page {s['page_number']} "
                            f"(similarity {s['similarity']:.2f})"
                        )
                        st.caption(s["text"][:500] + ("…" if len(s["text"]) > 500 else ""))
                st.divider()
