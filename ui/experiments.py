"""Experiment History (Section I). Save and compare evaluation runs."""

from __future__ import annotations

import json

import streamlit as st

from backend.experiment_manager import ExperimentManager
from ui.helpers import card, header, notification, pill


def render() -> None:
    header("Experiment History", "Compare evaluation runs over time")

    mgr = ExperimentManager()

    st.subheader("Saved Experiments")
    exps = mgr.list_experiments()
    if not exps:
        notification("No experiments yet. Run an evaluation to create one.", "info")
    else:
        for e in exps:
            with st.expander(
                f"{e['experiment_id']} • {e['dataset_name']} • {e['timestamp'][:16]}",
                expanded=False,
            ):
                c1, c2, c3, c4 = st.columns(4)
                with c1:
                    st.metric("Questions", e["num_questions"])
                with c2:
                    st.metric("Embedding", e["embedding_model"])
                with c3:
                    st.metric("LLM", e["llm_model"])
                with c4:
                    st.metric("Top-k", e["top_k"])
                st.caption(f"Chunk size: {e['chunk_size']} • overlap: {e['chunk_overlap']}")
                try:
                    metrics = json.loads(e["metrics"] or "{}")
                    if metrics:
                        cols = st.columns(len(metrics))
                        for i, (k, v) in enumerate(metrics.items()):
                            with cols[i]:
                                st.metric(k, v)
                except Exception:
                    pass
                if st.button(f"Delete {e['experiment_id']}", key=f"del_exp_{e['experiment_id']}"):
                    mgr.delete_experiment(e["experiment_id"])
                    notification("Experiment deleted.", "success")
                    st.rerun()

    st.divider()

    # Compare
    st.subheader("Compare Experiments")
    if len(exps) >= 2:
        selected = st.multiselect(
            "Select experiments to compare",
            options=[e["experiment_id"] for e in exps],
            default=[e["experiment_id"] for e in exps[:3]],
            key="compare_select",
        )
        if selected:
            comparison = mgr.compare(selected)
            st.dataframe(
                [
                    {
                        "experiment_id": e["experiment_id"],
                        "dataset": e["dataset_name"],
                        "timestamp": e["timestamp"][:16],
                        "questions": e["num_questions"],
                        "embedding": e["embedding_model"],
                        "llm": e["llm_model"],
                        "top_k": e["top_k"],
                        **(json.loads(e["metrics"] or "{}")),
                    }
                    for e in comparison
                ],
                use_container_width=True,
                hide_index=True,
            )
    else:
        notification("Run at least two evaluations to compare.", "info")
