"""Hallucination Analysis (Section F)."""

from __future__ import annotations

import streamlit as st

from backend.embeddings import EmbeddingModel
from backend.hallucination import HallucinationAnalyzer
from backend.llm_service import OllamaService, build_grounded_prompt
from backend.retrieval import Retriever
from backend.vector_store import VectorStore
from ui.helpers import card, header, notification, pill


def render(
    vector_store: VectorStore,
    embedding_model: EmbeddingModel,
    llm_service: OllamaService,
) -> None:
    header("Hallucination Analysis", "Check generated answers against retrieved evidence")

    if vector_store.count == 0:
        notification("No documents indexed yet. Upload and index PDFs first.", "info")
        return

    c1, c2 = st.columns([3, 1])
    with c1:
        question = st.text_input("Question", key="hall_question")
    with c2:
        top_k = st.slider("Top-k", 1, 20, 5, key="hall_top_k")

    run = st.button("Analyze answer", key="hall_run_btn")

    if run and question.strip():
        retriever = Retriever(vector_store, embedding_model, top_k=top_k)
        with st.spinner("Retrieving and generating..."):
            response = retriever.retrieve(question)
            contexts = [r.text for r in response.results]
            sources = [
                {
                    "document_name": r.document_name,
                    "page_number": r.page_number,
                    "text": r.text,
                }
                for r in response.results
            ]
            if response.results:
                prompt = build_grounded_prompt(question, sources)
                gen = llm_service.generate(prompt=prompt)
            else:
                gen = OllamaService.evidence_only_answer(question, [])

        analyzer = HallucinationAnalyzer(embedding_model)
        result = analyzer.analyze(
            question, gen.answer, contexts, sources
        )

        st.divider()
        st.subheader("Faithfulness Result")
        m1, m2 = st.columns(2)
        with m1:
            st.metric("Faithfulness score", f"{result.faithfulness_score:.3f}")
        with m2:
            supported = sum(1 for c in result.claims if c.supported)
            st.metric("Claims supported", f"{supported} / {len(result.claims)}")

        card(
            "Calculation method",
            result.calculation_method,
            kind="info",
        )
        notification(result.note, "warning")

        st.markdown("**Generated answer:**")
        st.write(gen.answer)
        st.markdown(f"*Provider: {gen.provider}*")

        # Supported vs unsupported
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Supported claims")
            sup = [c for c in result.claims if c.supported]
            if sup:
                for c in sup:
                    st.markdown(f"✅ {c.claim}  _(sim {c.similarity_to_evidence:.2f})_")
            else:
                st.caption("None")
        with col2:
            st.subheader("Unsupported claims (potential hallucinations)")
            uns = result.unsupported_claims
            if uns:
                for c in uns:
                    st.markdown(f"❌ {c.claim}  _(sim {c.similarity_to_evidence:.2f})_")
            else:
                st.caption("None — all claims supported by evidence")

        st.subheader("Confirmed hallucinations")
        if result.confirmed_hallucinations:
            for c in result.confirmed_hallucinations:
                st.error(c.claim)
        else:
            st.caption(
                "None confirmed. Automated checks flag unsupported claims; "
                "confirmation requires LLM-judge or human review."
            )

        with st.expander("Retrieved evidence used", expanded=False):
            for i, r in enumerate(response.results):
                st.markdown(
                    f"**[{i+1}] {r.document_name} — Page {r.page_number}** "
                    f"(sim {r.similarity:.3f})"
                )
                st.caption(r.text[:400] + ("…" if len(r.text) > 400 else ""))
