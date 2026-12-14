---
language: en
license: mit
tags:
  - sentence-transformers
  - embeddings
  - retrieval
  - rag
  - document-retrieval
model-index:
  - name: all-MiniLM-L6-v2
    results: []
---

# RAG Evaluation Embedding Model

Lightweight pretrained sentence embedding model for document retrieval in the
RAG Evaluation and Monitoring project.

## Model

**all-MiniLM-L6-v2** (sentence-transformers)

- Architecture: MiniLM (transformer) with mean pooling, 384-dimensional embeddings
- Source: https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2
- License: MIT (original model)
- Size: ~80 MB

## Important

This repository is a **model card only**. It does **not** contain pretrained
model weights and does **not** claim that a model was trained by this project.
The RAG application loads `sentence-transformers/all-MiniLM-L6-v2` from the
official Hugging Face Hub (or a local cache) at runtime. If that model or its
dependencies are unavailable, a TF-IDF fallback is used.

## Intended Use

Document retrieval and semantic similarity search within the RAG Evaluation
and Monitoring application. Used to embed PDF text chunks and user queries for
vector-based retrieval.

## Limitations

- English-language only (trained primarily on English data)
- 384-dimensional vectors may be less precise than larger models
- Not fine-tuned or trained by this project — this is a pretrained model from
  sentence-transformers, used as-is

## Loading Instructions

```python
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
embeddings = model.encode(["Your text here"])
```

The RAG application loads this model from the Hugging Face Hub or a local cache.
If the model or dependencies are unavailable, a TF-IDF fallback is used.

## Model Evaluation Methodology

Embedding quality is evaluated indirectly through RAG retrieval metrics:
Context Precision, Context Recall, and retrieval latency, measured in the
RAG Evaluation section of the application. These are lightweight proxy metrics,
not intrinsic embedding benchmarks.

## License

MIT License (inherited from the original pretrained model).
