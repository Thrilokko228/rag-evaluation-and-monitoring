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

**PDF Chatbot + RAG Evaluation + LLMOps + RAGOps**

Upload PDFs, ask document-grounded questions, inspect retrieved passages, evaluate retrieval and answer quality, analyze unsupported claims, and review pipeline monitoring.

## Hosted runtime notes

- Runs as a Docker Space using the repository Dockerfile and Streamlit app.
- Ollama is a local-only optional provider and is not bundled in this hosted Space. When Ollama is unavailable, the app uses its evidence-only response fallback.
- The lightweight TF-IDF embedding fallback is available without downloading a transformer model. The optional sentence-transformers model can be enabled when sufficient memory and disk are available.
- Space local storage is ephemeral unless persistent storage is enabled in the Space settings. User documents and the Chroma database are stored under /data when a persistent volume is attached.
- Do not upload confidential documents to a public Space. Use private deployment for sensitive files.

## Features

- PDF knowledge base with page-level source tracking
- Grounded PDF chatbot with citations
- Retrieval inspector and similarity ranking
- RAG evaluation with clearly labelled proxy metrics
- Hallucination/faithfulness analysis
- LLMOps and RAGOps monitoring
- Experiment history and downloadable reports

## Metric transparency

Context Precision, Context Recall, Answer Relevance, and Faithfulness are lightweight proxy metrics, not genuine RAGAS scores. Genuine judge-based RAGAS evaluation requires a configured judge model. The hosted app does not pretend that Ollama is running when it is not.

## Local development

See the full project README at https://github.com/Thrilokko228/rag-evaluation-and-monitoring for local setup, optional Ollama configuration, tests, and architecture.

## License

MIT
