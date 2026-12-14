"""Tests for retrieval."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from backend.embeddings import EmbeddingModel
from backend.retrieval import Retriever, RetrievalResponse
from backend.vector_store import VectorStore


def test_retriever_empty_store():
    # In-memory ChromaDB with a unique collection name avoids cross-test
    # contamination and file locks.
    vs = VectorStore(collection_name="retrieval_empty_test", in_memory=True)
    vs.initialize()
    em = EmbeddingModel()
    em.initialize(sample_texts=["anything"])
    r = Retriever(vs, em, top_k=5)
    response = r.retrieve("anything")
    assert isinstance(response, RetrievalResponse)
    assert response.empty is True
    assert response.results == []
