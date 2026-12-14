# Hugging Face deployment - RAG Evaluation and Monitoring

This folder contains deployment configuration for the Hugging Face Space.

## Static Demo (Hugging Face Static Space)

The static demo lives in `deployment/static/` and can be deployed as a Hugging
Face Static Space. It is a frontend-only demonstration using sample data and
does not require Ollama or a Python backend.

## Full Application

The full Streamlit application is in the project root (`app.py`). It requires a
Python backend and Ollama (optional). Hugging Face Spaces free tier does not
guarantee CPU compute for arbitrary Streamlit apps, so the full application is
kept deployment-ready but is not hosted as a live Space unless eligible free
compute is available.

Files:
- deployment/static/index.html   - static frontend demo
- deployment/static/style.css    - static frontend styles
- deployment/static/app.js       - static frontend logic
- deployment/huggingface/README.md - model card for embedding model repo
- deployment/huggingface/requirements.txt - (if needed)

See README_HUGGINGFACE.md for deployment instructions.
