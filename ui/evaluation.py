"""RAG Evaluation (Section E). CSV upload, validation, run, download."""

from __future__ import annotations

import base64
import io
import time

import streamlit as st

from backend.evaluator import Evaluator
from backend.embeddings import EmbeddingModel
from backend.llm_service import OllamaService
from backend.monitoring import Monitoring
from backend.vector_store import VectorStore
from ui.helpers import card, header, notification, pill


def render(
    vector_store: VectorStore,
    embedding_model: EmbeddingModel,
    llm_service: OllamaService,
    monitoring: Monitoring,
) -> None:
    header("RAG Evaluation", "Evaluate RAG quality from a CSV dataset")

    st.subheader("1. Upload evaluation CSV")
    st.markdown(
        "Required columns: **question**, **reference**. "
        "Optional: **reference_contexts**, **ground_truth**. "
        "UTF-8 and UTF-8-SIG supported. .txt files are rejected."
    )

    uploaded = st.file_uploader("Choose a CSV file", type=["csv"], key="eval_upload_csv")
    example_csv = None
    if st.button("Download example CSV", key="eval_example_btn"):
        example_csv = Evaluator.example_csv()

    if example_csv:
        st.download_button(
            "Download example_evaluation.csv",
            data=example_csv,
            file_name="example_evaluation.csv",
            mime="text/csv",
            key="eval_download_example",
        )

    dataset_rows = None
    dataset_name = "uploaded_dataset"

    if uploaded is not None:
        # Reject non-csv by extension already handled by type=[csv], but
        # validate content too.
        raw = uploaded.getvalue()
        try:
            dataset_rows = Evaluator.load_csv(raw)
            dataset_name = uploaded.name.rsplit(".", 1)[0]
            notification(
                f"Loaded {len(dataset_rows)} rows from {uploaded.name}", "success"
            )
            # Preview
            st.subheader("Preview")
            st.dataframe(dataset_rows[:10], use_container_width=True, hide_index=True)
        except ValueError as exc:
            notification(str(exc), "error")
            dataset_rows = None
        except Exception as exc:  # noqa: BLE001
            notification(f"Failed to read CSV: {exc}", "error")
            dataset_rows = None

    st.divider()

    # Config
    st.subheader("2. Configure evaluation")
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        chunk_size = st.number_input("Chunk size", 100, 4000, 500, step=50, key="eval_chunk_size")
    with c2:
        chunk_overlap = st.number_input("Chunk overlap", 0, 1000, 50, step=10, key="eval_chunk_overlap")
    with c3:
        top_k = st.number_input("Top-k", 1, 20, 5, step=1, key="eval_top_k")
    with c4:
        st.write("")
        st.write("")
        run_btn = st.button("Run evaluation", key="eval_run_btn", type="primary")

    if run_btn:
        if not dataset_rows:
            notification("Please upload a valid CSV dataset first.", "error")
            return
        if vector_store.count == 0:
            notification(
                "No documents indexed. Index PDFs in the Knowledge Base first.", "error"
            )
            return

        _run_evaluation(
            dataset_rows, dataset_name, chunk_size, chunk_overlap, top_k,
            vector_store, embedding_model, llm_service, monitoring,
        )


def _run_evaluation(rows, dataset_name, chunk_size, chunk_overlap, top_k,
                    vector_store, embedding_model, llm_service, monitoring) -> None:
    evaluator = Evaluator(
        vector_store=vector_store,
        embedding_model=embedding_model,
        llm_service=llm_service,
        top_k=int(top_k),
    )

    progress = st.progress(0)
    status = st.empty()
    t0 = time.perf_counter()

    try:
        result = evaluator.run(
            rows, dataset_name=dataset_name,
            chunk_size=int(chunk_size), chunk_overlap=int(chunk_overlap),
        )
    except Exception as exc:  # noqa: BLE001
        notification(f"Evaluation failed: {exc}", "error")
        return

    elapsed = (time.perf_counter() - t0) * 1000
    progress.progress(1.0)
    status.text("Evaluation complete.")

    st.divider()
    st.subheader("3. Results")

    avg = result.averages
    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.metric("Context Precision", f"{avg.get('context_precision',0):.3f}")
    with m2:
        st.metric("Context Recall", f"{avg.get('context_recall',0):.3f}")
    with m3:
        st.metric("Answer Relevance", f"{avg.get('answer_relevance',0):.3f}")
    with m4:
        st.metric("Faithfulness", f"{avg.get('faithfulness',0):.3f}")

    c5, c6 = st.columns(2)
    with c5:
        st.metric("Avg Retrieval Latency", f"{avg.get('avg_retrieval_latency_ms',0):.1f} ms")
    with c6:
        st.metric("Avg Generation Latency", f"{avg.get('avg_generation_latency_ms',0):.1f} ms")

    st.markdown(
        f"**Embedding:** {pill(result.embedding_model, 'info')}  "
        f"**LLM:** {pill(result.llm_model, 'info')}  "
        f"**Top-k:** {result.top_k}  "
        f"**Questions:** {result.num_questions}",
        unsafe_allow_html=True,
    )

    # Metric method note
    card(
        "Metric definitions (proxies)",
        "Context Precision, Context Recall, Answer Relevance, and Faithfulness are "
        "lightweight proxy implementations (embedding/term overlap based), NOT genuine "
        "RAGAS scores. RAGAS metrics require an LLM judge and reference answers. "
        "Latencies are measured in milliseconds.",
        kind="info",
    )

    st.subheader("Per-question results")
    st.dataframe(
        [
            {
                "question": r.question,
                "reference": r.reference,
                "answer": r.answer[:120] + ("…" if len(r.answer) > 120 else ""),
                "context_precision": r.context_precision,
                "context_recall": r.context_recall,
                "answer_relevance": r.answer_relevance,
                "faithfulness": r.faithfulness,
                "retrieval_ms": r.retrieval_latency_ms,
                "gen_ms": r.generation_latency_ms,
            }
            for r in result.rows
        ],
        use_container_width=True,
        hide_index=True,
    )

    # Download CSV
    csv_bytes = result.to_csv().encode("utf-8")
    st.download_button(
        "Download evaluation results CSV",
        data=csv_bytes,
        file_name=f"evaluation_{dataset_name}_{int(time.time())}.csv",
        mime="text/csv",
        key="eval_download_results",
    )

    # Persist experiment
    from backend.experiment_manager import ExperimentManager
    import uuid
    exp = ExperimentManager()
    exp.save_experiment(
        experiment_id=str(uuid.uuid4())[:8],
        dataset_name=dataset_name,
        num_questions=result.num_questions,
        embedding_model=result.embedding_model,
        llm_model=result.llm_model,
        chunk_size=result.chunk_size,
        chunk_overlap=result.chunk_overlap,
        top_k=result.top_k,
        metrics=avg,
    )
    notification("Evaluation saved to experiment history.", "success")
    monitoring.record(
        component="evaluation",
        operation="run",
        model_name=embedding_model.provider,
        status="success",
        latency_ms=elapsed,
        metadata={"dataset": dataset_name, "questions": result.num_questions},
    )
