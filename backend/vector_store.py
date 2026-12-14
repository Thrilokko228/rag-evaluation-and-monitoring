"""Vector store using ChromaDB with persistent storage."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional

import numpy as np

from backend.chunking import Chunk
from backend.embeddings import EmbeddingModel
from config import CHROMA_COLLECTION_NAME, CHROMA_PERSIST_DIR


@dataclass
class SearchResult:
    """A single search result with provenance."""

    chunk_id: str
    text: str
    document_name: str
    document_path: str
    page_number: int
    chunk_index: int
    similarity: float
    rank: int
    embedding_model: str


class VectorStore:
    """ChromaDB-backed vector store with persistence.

    Falls back to an in-memory NumPy index if ChromaDB is unavailable.
    """

    def __init__(
        self,
        collection_name: str = CHROMA_COLLECTION_NAME,
        persist_dir: str | Path = CHROMA_PERSIST_DIR,
        embedding_model: Optional[EmbeddingModel] = None,
        in_memory: bool = False,
    ) -> None:
        self.collection_name = collection_name
        self.persist_dir = Path(persist_dir)
        self.in_memory = in_memory
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self.embedding_model = embedding_model or EmbeddingModel()
        self._client = None
        self._collection = None
        self._use_chroma = False
        self._fallback_ids: list[str] = []
        self._fallback_texts: list[str] = []
        self._fallback_metadatas: list[dict] = []
        self._fallback_embeddings: list[list[float]] = []
        self._initialized = False

    # ------------------------------------------------------------------
    # Init
    # ------------------------------------------------------------------
    def initialize(self, sample_texts: Optional[Iterable[str]] = None) -> str:
        """Initialize the store and embedding model. Returns provider name."""
        if self._initialized:
            return "chromadb" if self._use_chroma else "fallback"

        sample_list = list(sample_texts) if sample_texts else []
        embed_provider = self.embedding_model.initialize(sample_list)

        try:
            import chromadb  # type: ignore
            from chromadb.config import Settings  # type: ignore

            if self.in_memory:
                self._client = chromadb.EphemeralClient(
                    settings=Settings(anonymized_telemetry=False),
                )
            else:
                self._client = chromadb.PersistentClient(
                    path=str(self.persist_dir),
                    settings=Settings(anonymized_telemetry=False),
                )
            self._collection = self._client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"},
            )
            self._use_chroma = True
        except Exception:  # noqa: BLE001
            self._client = None
            self._collection = None
            self._use_chroma = False

        self._initialized = True
        return self.embedding_model.provider

    @property
    def provider(self) -> str:
        return "chromadb" if self._use_chroma else "fallback"

    @property
    def count(self) -> int:
        if self._use_chroma and self._collection is not None:
            return self._collection.count()
        return len(self._fallback_ids)

    # ------------------------------------------------------------------
    # Add / index chunks
    # ------------------------------------------------------------------
    def add_chunks(self, chunks: Iterable[Chunk], embeddings: Iterable[Iterable[float]]) -> int:
        """Add chunks with their precomputed embeddings. Returns number added."""
        chunks = list(chunks)
        embeddings = [list(e) for e in embeddings]
        if len(chunks) != len(embeddings):
            raise ValueError("chunks and embeddings length mismatch")

        if not chunks:
            return 0

        ids = [f"{c.document_name}_p{c.page_number}_c{c.chunk_index}" for c in chunks]
        metadatas = [
            {
                "document_name": c.document_name,
                "document_path": c.document_path,
                "page_number": c.page_number,
                "chunk_index": c.chunk_index,
            }
            for c in chunks
        ]

        if self._use_chroma and self._collection is not None:
            self._collection.add(
                ids=ids,
                documents=[c.text for c in chunks],
                metadatas=metadatas,
                embeddings=embeddings,
            )
        else:
            self._fallback_ids.extend(ids)
            self._fallback_texts.extend([c.text for c in chunks])
            self._fallback_metadatas.extend(metadatas)
            self._fallback_embeddings.extend(embeddings)
        return len(chunks)

    def reset(self) -> None:
        """Clear all indexed data."""
        if self._use_chroma and self._collection is not None:
            try:
                self._client.delete_collection(name=self.collection_name)
            except Exception:  # noqa: BLE001
                pass
            self._collection = self._client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"},
            )
        self._fallback_ids = []
        self._fallback_texts = []
        self._fallback_metadatas = []
        self._fallback_embeddings = []

    # ------------------------------------------------------------------
    # Query
    # ------------------------------------------------------------------
    def query(
        self,
        query_text: str,
        top_k: int = 5,
        embedding_model: Optional[EmbeddingModel] = None,
    ) -> list[SearchResult]:
        """Retrieve top-k most similar chunks for a query."""
        embed_model = embedding_model or self.embedding_model

        if self._use_chroma and self._collection is not None:
            if self._collection.count() == 0:
                return []
            q_emb = embed_model.encode_one(query_text)
            results = self._collection.query(
                query_embeddings=[q_emb],
                n_results=min(top_k, self._collection.count()),
                include=["documents", "metadatas", "distances"],
            )
            return self._format_chroma_results(results, embed_model.provider)

        # Fallback in-memory cosine search
        if not self._fallback_embeddings:
            return []
        # Encode the query with the same embedder used for indexed chunks.
        q_emb = embed_model.encode_one(query_text)
        emb_arr = np.asarray(self._fallback_embeddings, dtype="float32")
        q_arr = np.asarray(q_emb, dtype="float32")
        # Cosine similarity (vectors are normalized)
        sims = emb_arr @ q_arr / (
            np.linalg.norm(emb_arr, axis=1) * np.linalg.norm(q_arr) + 1e-12
        )
        order = np.argsort(-sims)[:top_k]
        out: list[SearchResult] = []
        for rank, idx in enumerate(order, start=1):
            i = int(idx)
            out.append(
                SearchResult(
                    chunk_id=self._fallback_ids[i],
                    text=self._fallback_texts[i],
                    document_name=self._fallback_metadatas[i]["document_name"],
                    document_path=self._fallback_metadatas[i]["document_path"],
                    page_number=int(self._fallback_metadatas[i]["page_number"]),
                    chunk_index=int(self._fallback_metadatas[i]["chunk_index"]),
                    similarity=float(sims[i]),
                    rank=rank,
                    embedding_model=embed_model.provider,
                )
            )
        return out

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _format_chroma_results(self, results, provider: str) -> list[SearchResult]:
        out: list[SearchResult] = []
        ids = results.get("ids", [[]])[0]
        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]
        for rank, (cid, text, meta, dist) in enumerate(zip(ids, docs, metas, distances), start=1):
            # Chroma cosine distance -> similarity = 1 - distance
            similarity = 1.0 - float(dist)
            out.append(
                SearchResult(
                    chunk_id=cid,
                    text=text,
                    document_name=meta.get("document_name", ""),
                    document_path=meta.get("document_path", ""),
                    page_number=int(meta.get("page_number", 0)),
                    chunk_index=int(meta.get("chunk_index", 0)),
                    similarity=similarity,
                    rank=rank,
                    embedding_model=provider,
                )
            )
        return out

    # ------------------------------------------------------------------
    # Document-level deletion (by document name)
    # ------------------------------------------------------------------
    def delete_document(self, document_name: str) -> int:
        """Delete all chunks belonging to a document. Returns number deleted."""
        deleted = 0
        if self._use_chroma and self._collection is not None:
            try:
                self._collection.delete(where={"document_name": document_name})
                # Chroma delete doesn't return count reliably; count remaining
            except Exception:  # noqa: BLE001
                pass
            # Recompute count not trivial; return best effort
            return deleted
        # Fallback: filter
        keep = [
            i
            for i, m in enumerate(self._fallback_metadatas)
            if m.get("document_name") != document_name
        ]
        deleted = len(self._fallback_ids) - len(keep)
        self._fallback_ids = [self._fallback_ids[i] for i in keep]
        self._fallback_texts = [self._fallback_texts[i] for i in keep]
        self._fallback_metadatas = [self._fallback_metadatas[i] for i in keep]
        self._fallback_embeddings = [self._fallback_embeddings[i] for i in keep]
        return deleted

    def get_document_names(self) -> list[str]:
        if self._use_chroma and self._collection is not None:
            try:
                res = self._collection.get(include=["metadatas"])
                names = sorted({m.get("document_name", "") for m in res.get("metadatas", [])})
                return [n for n in names if n]
            except Exception:  # noqa: BLE001
                return []
        return sorted({m.get("document_name", "") for m in self._fallback_metadatas})
