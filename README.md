# RAG Evaluation and Monitoring

**PDF Chatbot + RAG Evaluation + LLMOps + RAGOps**

A complete document-grounded AI question-answering system that allows users to upload PDFs, chat with their documents, inspect retrieval results, evaluate RAG quality, detect unsupported answers, and monitor LLM and RAG pipeline performance.

## Tech Stack

- **Frontend:** Streamlit, custom CSS, Plotly charts
- **Backend:** Python 3.11, modular architecture, SQLite
- **PDF processing:** PyMuPDF (fitz) with page-level source tracking
- **Embeddings:** sentence-transformers (`all-MiniLM-L6-v2`) with TF-IDF fallback
- **Vector database:** ChromaDB (persistent)
- **LLM:** Ollama (`qwen2.5:3b`) with evidence-only fallback
- **Evaluation:** RAGAS-compatible design with clearly labeled proxy metrics
- **Testing:** pytest

## Project Structure

```
E:\RAG_Evaluation_and_Monitoring
├── app.py                      # Main Streamlit entry point
├── config.py                   # Configuration
├── requirements.txt            # Python dependencies
├── README.md                   # This file
├── .gitignore                  # Git ignore rules
│
├── backend/                    # Backend modules
│   ├── pdf_processor.py        # PDF extraction + page tracking
│   ├── chunking.py             # Configurable chunking
│   ├── embeddings.py           # Embeddings + TF-IDF fallback
│   ├── vector_store.py         # ChromaDB vector store
│   ├── retrieval.py            # Retrieval layer
│   ├── llm_service.py          # Ollama + evidence-only fallback
│   ├── rag_pipeline.py         # RAG pipeline
│   ├── hallucination.py        # Hallucination/faithfulness analysis
│   ├── evaluator.py            # RAG evaluation
│   ├── monitoring.py           # LLMOps monitoring
│   └── experiment_manager.py   # Experiment history
│
├── database/                   # SQLite layer
│   ├── db.py
│   └── models.py
│
├── ui/                         # Streamlit UI sections
│   ├── dashboard.py            # Overview
│   ├── knowledge_base.py       # PDF KB
│   ├── chatbot.py              # PDF Chatbot
│   ├── retrieval_inspector.py  # Retrieval Inspector
│   ├── evaluation.py           # RAG Evaluation
│   ├── hallucination_analysis.py
│   ├── monitoring.py           # LLMOps/RAGOps
│   ├── experiments.py          # Experiment History
│   ├── reports.py              # Reports
│   └── helpers.py              # UI helpers
│
├── assets/
│   └── styles.css              # Custom CSS
│
├── tests/                      # pytest tests
├── data/                       # Local persistent storage
├── scripts/                    # PowerShell scripts
└── deployment/                 # Hugging Face / GitHub deployment
```

## Setup (Windows PowerShell)

```powershell
# 1. Create and activate virtual environment
.\scripts\setup.ps1

# 2. Start the application
.\scripts\start.ps1
```

Then open: http://localhost:8501

## Scripts

- `scripts/setup.ps1` — create venv, install dependencies
- `scripts/start.ps1` — start Streamlit app
- `scripts/stop.ps1` — stop the app
- `scripts/doctor.ps1` — environment diagnostics

## Features

- **A. Overview Dashboard** — system metrics, pipeline health, charts
- **B. PDF Knowledge Base** — upload, extract, chunk, embed, index, delete, re-index
- **C. PDF Chatbot** — grounded Q&A with citations (doc + page)
- **D. Retrieval Inspector** — inspect chunks, similarity, ranking, timing
- **E. RAG Evaluation** — CSV upload/validation, proxy metrics, download results
- **F. Hallucination Analysis** — claim-support analysis, faithfulness score
- **G. LLMOps Monitoring** — model performance, errors, latency (SQLite)
- **H. RAGOps Monitoring** — ingestion, chunking, embedding, indexing status
- **I. Experiment History** — save and compare evaluation runs
- **J. Reports** — downloadable CSV and PDF reports

## Evaluation Metric Notes

Context Precision, Context Recall, Answer Relevance, and Faithfulness are implemented as **lightweight proxies** (embedding/term-overlap based), NOT genuine RAGAS scores. RAGAS metrics require an LLM judge. Latencies are measured in milliseconds. No scores are fabricated.

## Ollama

Install Ollama from https://ollama.com and pull the default model:

```powershell
ollama pull qwen2.5:3b
```

If Ollama is unavailable, the app uses an evidence-only fallback.

## License

MIT
