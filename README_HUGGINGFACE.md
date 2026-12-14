# RAG Evaluation and Monitoring — Hugging Face Deployment

## Overview

This project is a local-first RAG evaluation and monitoring system. This document
describes how to deploy it on Hugging Face.

## Repositories

- **GitHub source:** https://github.com/<your-username>/rag-evaluation-and-monitoring
- **Hugging Face Model:** https://huggingface.co/<your-username>/rag-evaluation-embedding-model
- **Hugging Face Space:** https://huggingface.co/spaces/<your-username>/rag-evaluation-and-monitoring

## Deployment Targets

### Target 1: Free Static Demo (Hugging Face Static Space)

A polished HTML/CSS/JS frontend demonstrating the project features using sample
data. Deploy the contents of `deployment/static/` as a Hugging Face Static Space.
No backend, no Ollama, no compute cost.

Labelled as demo/sample data — never presented as live model output.

### Target 2: Full Application

The complete Streamlit app (`app.py`) runs locally with Ollama and a local
vector store. Hugging Face Spaces free tier does not guarantee the CPU compute
needed to run a Streamlit + Python backend, so the full app is kept
deployment-ready but is not hosted live unless eligible free compute becomes
available.

Ollama is optional and remains a local-only feature. The hosted demo does not
require Ollama.

## Static Files

- `deployment/static/index.html`
- `deployment/static/style.css`
- `deployment/static/app.js`

## Model

Embedding model: `sentence-transformers/all-MiniLM-L6-v2` (referenced from
Hugging Face Hub, not redistributed).

See `deployment/huggingface/README.md` for the model card.
