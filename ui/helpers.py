"""Shared UI helpers: page config, custom CSS, cards, notifications."""

from __future__ import annotations

import streamlit as st


def set_page_config() -> None:
    st.set_page_config(
        page_title="RAG Evaluation and Monitoring",
        page_icon="📚",
        layout="wide",
        initial_sidebar_state="expanded",
    )


def inject_css(css_path) -> None:
    """Inject custom CSS from file path."""
    try:
        with open(css_path, "r", encoding="utf-8") as f:
            css = f.read()
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        pass


def header(title: str, subtitle: str) -> None:
    st.markdown(
        f"""
        <div class="app-header">
          <div class="app-title">{title}</div>
          <div class="app-subtitle">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def card(title: str, body: str, kind: str = "info") -> None:
    """Render a styled card."""
    st.markdown(
        f"""
        <div class="card card-{kind}">
          <div class="card-title">{title}</div>
          <div class="card-body">{body}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def metric_card(label: str, value, delta: str | None = None) -> None:
    delta_html = f"<div class='metric-delta'>{delta}</div>" if delta else ""
    st.markdown(
        f"""
        <div class="metric-card">
          <div class="metric-label">{label}</div>
          <div class="metric-value">{value}</div>
          {delta_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def notification(message: str, kind: str = "info") -> None:
    kind_map = {"success": "success", "error": "error", "warning": "warn", "info": "info"}
    st.markdown(
        f"<div class='notif notif-{kind_map.get(kind,'info')}'>{message}</div>",
        unsafe_allow_html=True,
    )


def pill(text: str, kind: str = "neutral") -> str:
    return f"<span class='pill pill-{kind}'>{text}</span>"
