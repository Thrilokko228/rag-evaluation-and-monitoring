"""RAG Evaluation and Monitoring - main Streamlit application.

Run with: streamlit run app.py
"""

from __future__ import annotations

import streamlit as st

from backend.embeddings import EmbeddingModel
from backend.llm_service import OllamaService
from backend.monitoring import Monitoring
from backend.vector_store import VectorStore
from config import APP_TITLE, APP_SUBTITLE, EMBEDDING_MODEL_NAME
from ui.dashboard import render as render_dashboard
from ui.helpers import inject_css, set_page_config
from ui.chatbot import render as render_chatbot
from ui.hallucination_analysis import render as render_hallucination
from ui.knowledge_base import render as render_knowledge_base
from ui.monitoring import render as render_monitoring
from ui.reports import render as render_reports
from ui.retrieval_inspector import render as render_retrieval_inspector
from ui.evaluation import render as render_evaluation
from ui.experiments import render as render_experiments\nfrom ui.security import render as render_security


# ---------------------------------------------------------------------------
# Shared singletons (cached across reruns)
# ---------------------------------------------------------------------------
@st.cache_resource
def get_vector_store() -> VectorStore:
    return VectorStore()


@st.cache_resource
def get_embedding_model() -> EmbeddingModel:
    return EmbeddingModel()


@st.cache_resource
def get_llm_service() -> OllamaService:
    return OllamaService()


@st.cache_resource
def get_monitoring() -> Monitoring:
    return Monitoring()


def main() -> None:
    set_page_config()
    inject_css("assets/styles.css")

    # Initialize shared resources
    vector_store = get_vector_store()
    embedding_model = get_embedding_model()
    llm_service = get_llm_service()
    monitoring = get_monitoring()

    # Initialize vector store + embedding model (lazy, cached)
    if "vs_initialized" not in st.session_state:
        provider = vector_store.initialize()
        emb_provider = embedding_model.provider
        st.session_state.vs_initialized = True
        st.session_state.embed_provider = emb_provider
        st.session_state.vs_provider = provider

    # Sidebar navigation
    st.sidebar.title("📚 RAG Evaluation & Monitoring")
    st.sidebar.caption(APP_SUBTITLE)
    st.sidebar.divider()

    pages = {
        "Overview Dashboard": render_dashboard,
        "PDF Knowledge Base": render_knowledge_base,
        "PDF Chatbot": render_chatbot,
        "Retrieval Inspector": render_retrieval_inspector,
        "RAG Evaluation": render_evaluation,
        "Hallucination Analysis": render_hallucination,
        "LLMOps & RAGOps Monitoring": render_monitoring,
        "Experiment History": render_experiments,
        "Reports": render_reports,\n        "Upload Security": render_security,
    }

    selection = st.sidebar.radio("Navigate", list(pages.keys()), key="nav_radio")
    st.sidebar.divider()

    # Status indicators in sidebar
    st.sidebar.subheader("Status")
    ollama_ok, ollama_err = llm_service.is_available()
    st.sidebar.markdown(
        f"Ollama: {'🟢 online' if ollama_ok else '🔴 offline'}"
    )
    st.sidebar.markdown(
        f"Vector DB: {'🟢 chromadb' if st.session_state.get('vs_provider') == 'chromadb' else '🟡 fallback'}"
    )
    st.sidebar.markdown(
        f"Embedding: {st.session_state.get('embed_provider','—')}"
    )
    st.sidebar.markdown(f"Indexed chunks: {vector_store.count}")
    st.sidebar.divider()
    st.sidebar.caption("RAG Evaluation and Monitoring • Local-first")

    # Render selected page
    pages[selection](
        vector_store=vector_store,
        embedding_model=embedding_model,
        llm_service=llm_service,
        monitoring=monitoring,
    )


if __name__ == "__main__":
    main()
