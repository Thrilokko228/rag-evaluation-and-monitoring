---
title: RAG Evaluation and Monitoring
emoji: 📚
colorFrom: blue
colorTo: indigo
sdk: docker
pinned: false
license: mit
short_description: PDF chatbot with RAG evaluation, hallucination checks and LLMOps/RAGOps monitoring.
---

# RAG Evaluation and Monitoring

[![Hugging Face Space](https://img.shields.io/badge/%F0%9F%A4%97-Hugging%20Face%20Demo-yellow)](https://huggingface.co/spaces/thrilokkotapati/rag-evaluation-and-monitoring)
[![GitHub Repository](https://img.shields.io/badge/GitHub-Source%20Code-black?logo=github)](https://github.com/Thrilokko228/rag-evaluation-and-monitoring)

**Live Hugging Face preview:** https://huggingface.co/spaces/thrilokkotapati/rag-evaluation-and-monitoring  
**GitHub source:** https://github.com/Thrilokko228/rag-evaluation-and-monitoring  
**More Hugging Face projects:** https://huggingface.co/thrilokkotapati

**PDF Chatbot + RAG Evaluation + LLMOps + RAGOps**

A complete document-grounded AI question-answering system that lets users upload PDFs, chat with their documents, inspect retrieval results, evaluate RAG quality, detect unsupported answers, and monitor LLM and RAG pipeline performance.

## Tech stack

- Frontend: Streamlit, custom CSS, Plotly charts
- Backend: Python 3.11, modular architecture, SQLite
- PDF processing: PyMuPDF with page-level source tracking
- Embeddings: sentence-transformers (all-MiniLM-L6-v2) with TF-IDF fallback
- Vector database: ChromaDB with in-memory fallback
- LLM: Ollama (qwen2.5:3b) locally, with evidence-only fallback
- Evaluation: lightweight, clearly labelled proxy metrics
- Testing: pytest

## Features

1. Overview dashboard with system metrics and pipeline charts
2. PDF knowledge base: upload, extract, chunk, embed, index, delete and re-index
3. PDF chatbot: grounded Q&A with document and page citations
4. Retrieval inspector: inspect chunks, similarity, ranking and timing
5. RAG evaluation: CSV upload/validation, proxy metrics and downloadable results
6. Hallucination analysis: claim-support analysis and faithfulness proxy
7. LLMOps monitoring: model performance, errors and latency
8. RAGOps monitoring: ingestion, chunking, embedding and indexing status
9. Experiment history: save and compare evaluation runs
10. Reports: downloadable CSV and PDF reports

## Project structure

- app.py: Streamlit entry point
- config.py: paths and runtime configuration
- backend/: PDF processing, chunking, embeddings, vector store, retrieval, RAG pipeline, evaluation, hallucination analysis and monitoring
- database/: SQLite persistence and models
- ui/: dashboard, knowledge base, chatbot, inspector, evaluation, monitoring, experiments and reports
- assets/: custom CSS
- tests/: pytest suite
- deployment/: Hugging Face deployment notes and static UI preview

## Live website connection (private Tailscale)

**One-command Windows bootstrap (PowerShell):**

```powershell
irm https://raw.githubusercontent.com/Thrilokko228/rag-evaluation-and-monitoring/main/scripts/bootstrap-live.ps1 | iex
```

This clones/fast-forwards the project at `E:\\RAG_Evaluation_and_Monitoring`, preserves and refuses to overwrite uncommitted local changes, installs the Python dependencies, starts Ollama if needed, launches FastAPI, configures private Tailscale HTTPS on port 8443, and checks the health endpoint. It does not download the Ollama model automatically.

The Hugging Face Static Space now includes a live workspace for PDF upload, Ollama chat, citations and monitoring. The backend runs on your Windows PC through FastAPI and remains private behind Tailscale HTTPS. See [`deployment/LIVE_BACKEND.md`](deployment/LIVE_BACKEND.md). After setup, run `.\scripts\start-live.ps1` from PowerShell. The website uses the private endpoint on port 8443; the PC must be awake and the browser device must be signed in to the same Tailscale network. Never expose Ollama port 11434 or publish the backend through Tailscale Funnel.

API endpoints: `/health`, `/api/documents`, `/api/chat`, `/api/evaluate`, `/api/monitoring`.

## Local setup (Windows PowerShell)

```powershell
.\\scripts\\setup.ps1
.\\scripts\\start.ps1
```

Open http://localhost:8501. Ollama is optional; for local generation install Ollama and run `ollama pull qwen2.5:3b`.

## Hugging Face deployment

The live frontend preview is available at [RAG Evaluation and Monitoring on Hugging Face](https://huggingface.co/spaces/thrilokkotapati/rag-evaluation-and-monitoring). Browse the other public projects on the [Hugging Face profile](https://huggingface.co/thrilokkotapati).

The full Streamlit application is packaged with the root Dockerfile and listens on port 7860. Hosted Ollama is not bundled; the evidence-only fallback is used when Ollama is unavailable. Set up persistent Space storage to keep uploaded PDFs, ChromaDB indexes, monitoring history and cached models under /data. Hugging Face rejected creation of a Docker Space in this account with HTTP 402 (billing/payment method or PRO subscription required), so the currently published Space is a static frontend preview, not the full backend.

## Evaluation metric transparency

Context Precision, Context Recall, Answer Relevance and Faithfulness are lightweight proxies based on embedding/term overlap, not genuine RAGAS scores. Genuine judge-based RAGAS evaluation requires a configured LLM judge. The application must not present proxy scores as official RAGAS measurements.

## License

MIT
