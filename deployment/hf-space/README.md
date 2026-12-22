# Hosted Hugging Face Space

The root Hugging Face Space is a public, CPU-friendly demo that uses pypdf and TF-IDF retrieval. It is intentionally separate from the full local stack.

## Hosted limitations
- Session-scoped documents and index; no persistence.
- Text-based PDFs only; scanned PDFs need OCR.
- TF-IDF lexical retrieval and evidence-only output.
- Evaluation reports lexical retrieval proxies, not RAGAS or LLM-as-judge scores.
- No hosted Ollama, LangGraph agent, or cross-encoder reranker.

Do not upload confidential, patient, or regulated documents to the public Space.

## Full local application
Run the repository's Streamlit app and FastAPI service locally for persistent ChromaDB, sentence-transformer embeddings, local Ollama, SQLite monitoring, and experiment history. See README.md and deployment/LIVE_BACKEND.md.
