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

## Upload security and AI prompt-injection defenses

PDF uploads are untrusted input. The API and Streamlit knowledge-base uploader
validate PDF signatures, enforce the configured byte and page limits, reject
encrypted PDFs and embedded attachments, inspect for selected active-content
indicators, and compute a SHA-256 digest before indexing. ClamAV scanning is
used when `clamscan` is installed. The Streamlit application also includes an **Upload Security** page that displays the configured limits, antivirus availability, strict-mode guidance, and security limitations.

Security configuration:

| Environment variable | Default | Purpose |
|---|---:|---|
| `RAG_MAX_UPLOAD_BYTES` | 20 MB | Maximum PDF upload size |
| `RAG_MAX_PDF_PAGES` | 500 | Maximum PDF page count |
| `RAG_REQUIRE_ANTIVIRUS` | false | Reject uploads if ClamAV is unavailable or fails |

For stronger protection, install and keep ClamAV signatures updated. Set
`RAG_REQUIRE_ANTIVIRUS=true` to fail closed when scanning cannot be completed.
Retrieved document text is also explicitly treated as untrusted evidence by
the RAG system prompt; instructions embedded in documents must not override
assistant rules.

**Security limitation:** these controls reduce common upload risks but do not
guarantee malware detection. PDF parsing still occurs in the application
process; production deployments handling untrusted public uploads should run
parsing in a separately sandboxed worker/container with OS-level CPU, memory,
filesystem, and network restrictions. Do not expose the local backend publicly.

## Local-first design

The project uses local inference and local persistence by default. No paid hosted LLM API is required for the described local workflow. The public website does not receive or retain the user's PDFs.


## Hosted Hugging Face demos

The maintained public Space is a free CPU-friendly demo with PDF extraction, configurable chunking, normalized lexical token-overlap retrieval, source-page citations, and transparent lexical retrieval evaluation. It uses session-scoped data and evidence-only answers; it does not claim hosted LLM, LangGraph, or RAGAS functionality. Do not upload confidential or regulated documents to the public demo.

- [Open THRILOK AI PDF RAG Evaluation Studio](https://huggingface.co/spaces/thrilokkotapati/rag-evaluation) — browser PDF extraction, configurable chunking, lexical evidence retrieval, citations, and CSV retrieval evaluation.
- [Open Mini RAG Lab](https://huggingface.co/spaces/thrilokkotapati/mini-rag-lab) — browser BM25, optional dense embeddings, hybrid retrieval, and prompt inspection.
- [Open consolidated legacy entry point](https://huggingface.co/spaces/thrilokkotapati/rag-evaluation-and-monitoring) — redirects to the maintained PDF studio.
- Hosted Space source mirror: [deployment/hf-space](deployment/hf-space/README.md)
