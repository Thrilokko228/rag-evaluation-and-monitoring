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


def test_vector_store_numpy_fallback_query_encodes_query():
    from backend.chunking import Chunk

    embedder = EmbeddingModel()
    embedder.initialize(sample_texts=["cats are friendly pets", "cars use engines"])
    store = VectorStore(
        collection_name="retrieval_fallback_test",
        embedding_model=embedder,
        in_memory=True,
    )
    store.initialize()
    # Force the documented NumPy fallback regardless of whether ChromaDB is installed.
    store._use_chroma = False
    store._client = None
    store._collection = None

    chunks = [
        Chunk(
            text="cats are friendly pets",
            document_name="pets.pdf",
            document_path="pets.pdf",
            page_number=1,
            chunk_index=0,
        )
    ]
    store.add_chunks(chunks, [embedder.encode_one(chunks[0].text)])

    results = store.query("friendly cats", top_k=1)
    assert len(results) == 1
    assert results[0].document_name == "pets.pdf"



def test_vector_store_delete_document_removes_only_matching_chunks():
    from backend.chunking import Chunk
    embedder = EmbeddingModel()
    embedder.initialize(sample_texts=["alpha content", "beta content"])
    store = VectorStore(collection_name="delete_document_test", embedding_model=embedder, in_memory=True)
    store.initialize()
    store._use_chroma = False
    store._client = None
    store._collection = None
    chunks = [
        Chunk(text="alpha content", document_name="alpha.pdf", document_path="alpha.pdf", page_number=1, chunk_index=0),
        Chunk(text="beta content", document_name="beta.pdf", document_path="beta.pdf", page_number=1, chunk_index=0),
    ]
    store.add_chunks(chunks, [embedder.encode_one(c.text) for c in chunks])
    assert store.delete_document("alpha.pdf") == 1
    assert store.count == 1
    assert store.get_document_names() == ["beta.pdf"]
