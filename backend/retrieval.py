"""Retrieval layer: query embedding + vector search with timing."""

from __future__ import annotations

from dataclasses import dataclass
from time import perf_counter
from typing import Optional

from backend.vector_store import SearchResult, VectorStore
from backend.embeddings import EmbeddingModel


@dataclass
class RetrievalResponse:
    query: str
    results: list[SearchResult]
    execution_time_ms: float
    top_k: int
    embedding_model: str
    empty: bool


class Retriever:
    def __init__(
        self,
        vector_store: VectorStore,
        embedding_model: Optional[EmbeddingModel] = None,
        top_k: int = 5,
    ) -> None:
        self.vector_store = vector_store
        self.embedding_model = embedding_model or EmbeddingModel()
        self.top_k = top_k

    def retrieve(self, query: str, top_k: Optional[int] = None) -> RetrievalResponse:
        k = top_k if top_k is not None else self.top_k
        start = perf_counter()
        results = self.vector_store.query(query, top_k=k, embedding_model=self.embedding_model)
        elapsed_ms = (perf_counter() - start) * 1000.0
        return RetrievalResponse(
            query=query,
            results=results,
            execution_time_ms=elapsed_ms,
            top_k=k,
            embedding_model=self.embedding_model.provider,
            empty=len(results) == 0,
        )
