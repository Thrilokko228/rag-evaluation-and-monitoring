---
title: RAG Evaluation Lab
emoji: 📊
sdk: static
license: mit
---

# RAG Evaluation Lab

**Evaluate. Monitor. Improve.**

A responsive project website and private live-workspace interface for a local-first Retrieval-Augmented Generation evaluation and monitoring system.

- Public website: https://thrilokkotapati-rag-evaluation.static.hf.space/
- GitHub source: https://github.com/Thrilokko228/rag-evaluation-and-monitoring
- Embedding model: https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2

## What this project demonstrates

- PDF ingestion with page-aware text extraction
- Overlapping chunking and 384-dimensional embeddings
- Persistent ChromaDB vector storage
- Similarity retrieval and source-page references
- Local Ollama generation with qwen2.5:3b
- RAG evaluation and operational monitoring recorded in local SQLite

## Architecture and deployment boundary

This Space is a static frontend only. It does not host the private RAG engine, process uploaded PDFs, store user documents, or run Ollama.

| Component | Location |
|---|---|
| Public website | Hugging Face Static Space |
| FastAPI backend | Windows PC, 127.0.0.1:8010 |
| Private browser access | Tailscale Serve, HTTPS port 8443 |
| LLM inference | Local Ollama, 127.0.0.1:11434 |
| Embeddings, PDFs, ChromaDB, SQLite | Windows PC |

The browser must be signed in to the same Tailscale network as the Windows PC. The PC must be awake and the API running. The live panel checks the backend only when a visitor explicitly clicks Check connection.

## Security

- Keep ports 8010 and 11434 private.
- Do not enable Tailscale Funnel or public port forwarding.
- Never commit API keys or credentials to this public repository.
- The API key field is entered by the visitor and is not stored by this static site.
- Demo quality scores are fixed illustrative values and are clearly labelled as demo data.

For local setup, API details, and troubleshooting, see deployment/LIVE_BACKEND.md in the GitHub repository.
