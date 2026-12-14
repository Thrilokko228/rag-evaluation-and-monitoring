# Hugging Face deployment

This repository deploys the full Python/Streamlit application as a Hugging Face Docker Space.

## Deployment configuration

- Space ID: thrilokkotapati/rag-evaluation-and-monitoring
- SDK: Docker
- Entrypoint: root Dockerfile
- Port: 7860
- Python: 3.11
- Hosted LLM: evidence-only fallback when Ollama is unavailable
- Embeddings: TF-IDF fallback by default; sentence-transformers is optional

## Data and persistence

The container sets RAG_DATA_DIR=/data and HF_HOME=/data/.cache/huggingface. Attach persistent storage to the Space if uploaded PDFs, ChromaDB indexes, monitoring history, and cached models must survive container restarts. Without persistent storage, the Space filesystem is ephemeral.

## Important limitations

- Ollama is not installed in the hosted container. It remains supported for local development when the Ollama service is reachable.
- The free CPU runtime has finite RAM, CPU, and disk. Large PDFs, concurrent users, and transformer models may exceed those limits.
- Evaluation metrics currently implemented as lightweight proxies must be described as proxies, not as official RAGAS scores.
- Do not use a public Space for confidential documents.

## Deploy

Create a Docker Space named rag-evaluation-and-monitoring under the Hugging Face account, then upload the repository contents (including the root Dockerfile). Hugging Face builds and starts the Streamlit app on port 7860.

The separate deployment/static/ folder is an offline UI mock/demo and is not the full RAG backend.
