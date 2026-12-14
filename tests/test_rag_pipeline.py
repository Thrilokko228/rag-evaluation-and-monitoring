"""Tests for rag_pipeline (uses evidence-only fallback when Ollama unavailable)."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from backend.embeddings import EmbeddingModel
from backend.llm_service import OllamaService
from backend.monitoring import Monitoring
from backend.rag_pipeline import RAGPipeline
from backend.vector_store import VectorStore


def _make_pipeline():
    vs = VectorStore(collection_name="rag_pipeline_test", in_memory=True)
    vs.initialize()
    em = EmbeddingModel()
    em.initialize(sample_texts=["The capital of France is Paris."])
    llm = OllamaService()
    mon = Monitoring()
    return RAGPipeline(vs, em, llm, monitoring=mon, top_k=5), em, vs


def test_rag_pipeline_no_docs():
    pipe, _, _ = _make_pipeline()
    resp = pipe.ask("What is RAG?")
    assert resp.question == "What is RAG?"
    assert resp.answer is not None
    assert resp.sources == []
    assert resp.grounded is False


def test_rag_pipeline_with_docs():
    pipe, em, vs = _make_pipeline()

    from backend.chunking import Chunk
    chunks = [
        Chunk(text="The capital of France is Paris.", document_name="geo.pdf", document_path="/g.pdf", page_number=1, chunk_index=0),
        Chunk(text="Paris is the largest city in France.", document_name="geo.pdf", document_path="/g.pdf", page_number=1, chunk_index=1),
    ]
    embeddings = em.encode([c.text for c in chunks])
    vs.add_chunks(chunks, embeddings)

    resp = pipe.ask("What is the capital of France?")
    assert resp.grounded is True
    assert len(resp.sources) > 0
    assert resp.sources[0]["document_name"] == "geo.pdf"
