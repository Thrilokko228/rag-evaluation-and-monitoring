# RAG / LAB

> RAG Evaluation & Monitoring — Evaluate. Monitor. Improve.

**Evaluate. Monitor. Improve.**

**RAG / LAB** is a local-first Retrieval-Augmented Generation (RAG) application for document-grounded question answering, retrieval inspection, evaluation, and LLMOps/RAGOps monitoring.

- **Project website:** https://thrilokkotapati-rag-evaluation.static.hf.space/
- **Hugging Face Space:** https://huggingface.co/spaces/thrilokkotapati/rag-evaluation
- **Embedding model:** https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2

## Project overview

This project demonstrates an end-to-end RAG lifecycle:

1. Upload PDF documents and extract text while preserving page numbers.
2. Split extracted text into overlapping chunks.
3. Generate 384-dimensional embeddings with all-MiniLM-L6-v2.
4. Persist vectors and document/page metadata in ChromaDB.
5. Embed a user question and retrieve the most relevant chunks.
6. Pass retrieved evidence to local Ollama qwen2.5:3b.
7. Return an answer with source-document and page references.
8. Evaluate question/reference datasets and record operational events in SQLite.

## Main capabilities

| Area | Capability |
|---|---|
| Knowledge base | PDF upload, extraction, chunking, indexing, document metadata |
| RAG chat | Evidence-grounded answers with source-page references |
| Retrieval | Top-k retrieval, ranked chunks, similarity and timing inspection |
| Evaluation | CSV dataset validation and quality/latency proxy metrics |
| Hallucination analysis | Claim support and faithfulness-oriented checks |
| LLMOps | Model availability, requests, failures, latency and token-related telemetry |
| RAGOps | Ingestion, chunking, embedding and vector-indexing events |
| Experiments | Persist and compare evaluation runs |

## Architecture

```text
PDF
 ↓
Page-aware text extraction
 ↓
Chunking (size + overlap)
 ↓
all-MiniLM-L6-v2 embeddings
 ↓
Persistent ChromaDB
 ↓
Similarity retrieval (top-k)
 ↓
Local Ollama qwen2.5:3b
 ↓
Grounded answer + source pages
 ↓
Evaluation and SQLite monitoring
```

## Deployment and privacy boundary

The Hugging Face Space hosts the **public static website only**. The RAG engine is designed to run on the owner's Windows PC.

| Component | Deployment |
|---|---|
| Public frontend | Hugging Face Static Space |
| FastAPI | Windows PC, 127.0.0.1:8010 |
| Private remote access | Tailscale Serve, HTTPS port 8443 |
| Ollama | Windows PC, 127.0.0.1:11434 |
| PDFs, ChromaDB, SQLite | Local Windows storage |

For live access, the Windows PC must be awake, the API must be running, and the browser device must be signed in to the same Tailscale network. The static website may remain available when the private backend is offline; in that case, live operations are unavailable.

**Security:** keep ports 8010 and 11434 private. Do not enable Tailscale Funnel or public port forwarding. Never commit API keys, tokens, or credentials to the repository. The public website's sample evaluation values are explicitly illustrative and are not live model results.

See [deployment/LIVE_BACKEND.md](deployment/LIVE_BACKEND.md) for Windows setup and troubleshooting details.

## Repository structure

- `deployment/static/` — public static website assets and frontend API configuration
- `deployment/LIVE_BACKEND.md` — private backend deployment and troubleshooting notes
- `scripts/` — Windows bootstrap and operational scripts
- `api.py` — FastAPI application entry point
- `tests/` — automated tests

## Local-first design

The project uses local inference and local persistence by default. No paid hosted LLM API is required for the described local workflow. The public website does not receive or retain the user's PDFs.
