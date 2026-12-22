---
title: THRILOK AI - RAG Lab
emoji: 🧠
colorFrom: indigo
colorTo: blue
sdk: static
app_file: index.html
pinned: false
license: mit
---

# THRILOK AI — PDF RAG Evaluation Studio

This directory mirrors the public browser-only Hugging Face Space at https://huggingface.co/spaces/thrilokkotapati/rag-evaluation.

The demo extracts text from PDFs in the browser, chunks it, ranks evidence with a normalized lexical token-overlap baseline, displays source-page citations, and evaluates retrieval using transparent lexical proxies. It does not run a hosted LLM, LangGraph, RAGAS, OCR, or persistent backend. Documents remain in the browser session.

For the full local-first FastAPI + ChromaDB + Ollama implementation, see the repository root README and deployment/LIVE_BACKEND.md.
