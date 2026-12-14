"""Embedding generation with sentence-transformers and TF-IDF fallback."""

from __future__ import annotations

import hashlib
import math
import pickle
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, List, Optional, Sequence, Tuple

import numpy as np

from config import (
    EMBEDDING_CACHE_DIR,
    EMBEDDING_DEVICE,
    EMBEDDING_MODEL_NAME,
    EMBEDDING_BATCH_SIZE,
)


@dataclass
class EmbeddingResult:
    embeddings: List[List[float]]
    model_name: str
    dimension: int
    provider: str  # 'sentence-transformers' | 'tfidf'


class _TFIDFEmbedder:
    """Lightweight TF-IDF embedder as a dependency-free fallback."""

    def __init__(self) -> None:
        self.vocabulary: dict[str, int] = {}
        self.idf: dict[str, float] = {}
        self.dimension = 0
        self._fitted = False

    def _tokenize(self, text: str) -> List[str]:
        return re.findall(r"\w+", text.lower())

    def fit(self, texts: Iterable[str]) -> None:
        texts = list(texts)
        doc_freq: Counter[str] = Counter()
        tokenized: List[List[str]] = []
        vocab: set[str] = set()
        for t in texts:
            toks = self._tokenize(t)
            tokenized.append(toks)
            vocab.update(toks)
            for tok in set(toks):
                doc_freq[tok] += 1
        self.vocabulary = {tok: i for i, tok in enumerate(sorted(vocab))}
        self.dimension = len(self.vocabulary)
        n_docs = max(len(texts), 1)
        self.idf = {
            tok: math.log((n_docs + 1) / (df + 1)) + 1.0 for tok, df in doc_freq.items()
        }
        self._fitted = True

    def transform(self, texts: Iterable[str]) -> List[List[float]]:
        if not self._fitted:
            raise RuntimeError("TFIDF embedder not fitted")
        vectors: List[List[float]] = []
        for t in texts:
            toks = self._tokenize(t)
            tf: Counter[str] = Counter(toks)
            total = max(len(toks), 1)
            vec = [0.0] * self.dimension
            for tok, count in tf.items():
                idx = self.vocabulary.get(tok)
                if idx is None:
                    continue
                tf_val = count / total
                vec[idx] = tf_val * self.idf.get(tok, 0.0)
            # L2 normalize
            norm = math.sqrt(sum(v * v for v in vec)) or 1.0
            vectors.append([v / norm for v in vec])
        return vectors

    def fit_transform(self, texts: Iterable[str]) -> List[List[float]]:
        self.fit(texts)
        return self.transform(texts)


class EmbeddingModel:
    """Embedding model with caching and TF-IDF fallback.

    Prefers sentence-transformers (all-MiniLM-L6-v2). Falls back to TF-IDF
    when sentence-transformers/torch is unavailable or the model cannot load.
    """

    def __init__(
        self,
        model_name: str = EMBEDDING_MODEL_NAME,
        device: str = EMBEDDING_DEVICE,
        cache_dir: str | Path | None = EMBEDDING_CACHE_DIR,
        batch_size: int = EMBEDDING_BATCH_SIZE,
    ) -> None:
        self.model_name = model_name
        self.device = device
        self.cache_dir = Path(cache_dir) if cache_dir else None
        self.batch_size = batch_size
        self.provider: str = "tfidf"
        self.dimension: int = 0
        self._model: Optional[object] = None
        self._tfidf: Optional[_TFIDFEmbedder] = None
        self._initialized = False

    # ------------------------------------------------------------------
    # Initialization
    # ------------------------------------------------------------------
    def initialize(self, sample_texts: Optional[Sequence[str]] = None) -> str:
        """Initialize the embedder. Returns the provider actually in use."""
        if self._initialized:
            return self.provider

        # Try sentence-transformers first
        try:
            from sentence_transformers import SentenceTransformer  # type: ignore

            if self.cache_dir:
                self.cache_dir.mkdir(parents=True, exist_ok=True)
            self._model = SentenceTransformer(
                self.model_name, device=self.device, cache_folder=str(self.cache_dir)
            )
            # Determine dimension with a probe
            probe = self._model.encode(["dimension probe"], convert_to_numpy=True)
            self.dimension = int(probe.shape[1])
            self.provider = "sentence-transformers"
            self._initialized = True
            return self.provider
        except Exception as exc:  # noqa: BLE001
            # Fall through to TF-IDF fallback
            self._model = None
            self.provider = "tfidf"

        # TF-IDF fallback needs sample texts to fit vocabulary
        self._tfidf = _TFIDFEmbedder()
        if sample_texts:
            self._tfidf.fit(sample_texts)
        self.dimension = self._tfidf.dimension or 384
        self.provider = "tfidf"
        self._initialized = True
        return self.provider

    def ensure_fitted(self, texts: Sequence[str]) -> None:
        """Ensure TF-IDF fallback is fitted on the given corpus."""
        if self.provider == "tfidf" and self._tfidf is not None and not self._tfidf._fitted:
            self._tfidf.fit(list(texts))
            self.dimension = self._tfidf.dimension

    # ------------------------------------------------------------------
    # Encoding
    # ------------------------------------------------------------------
    def encode(self, texts: str | Iterable[str]) -> List[List[float]]:
        if isinstance(texts, str):
            texts = [texts]
        texts = list(texts)

        if self.provider == "sentence-transformers" and self._model is not None:
            embeddings = self._model.encode(
                texts,
                batch_size=self.batch_size,
                convert_to_numpy=True,
                show_progress_bar=False,
            )
            arr = np.asarray(embeddings, dtype="float32")
            # L2 normalize for cosine similarity
            norms = np.linalg.norm(arr, axis=1, keepdims=True)
            norms = np.where(norms == 0, 1.0, norms)
            arr = arr / norms
            return arr.tolist()

        # TF-IDF fallback
        if self._tfidf is None:
            self._tfidf = _TFIDFEmbedder()
        if not self._tfidf._fitted:
            self._tfidf.fit(texts)
        self.dimension = self._tfidf.dimension
        return self._tfidf.transform(texts)

    def encode_one(self, text: str) -> List[float]:
        return self.encode([text])[0]

    def similarity(self, a: List[float], b: List[float]) -> float:
        """Cosine similarity between two vectors (vectors assumed normalized)."""
        arr_a = np.asarray(a, dtype="float32")
        arr_b = np.asarray(b, dtype="float32")
        denom = (np.linalg.norm(arr_a) * np.linalg.norm(arr_b)) or 1.0
        return float(np.dot(arr_a, arr_b) / denom)


# ---------------------------------------------------------------------------
# Persistence helpers for embeddings (cache to disk)
# ---------------------------------------------------------------------------


def _cache_path(cache_dir: Path | None, model_name: str, texts_hash: str) -> Path:
    base = cache_dir or Path(".cache/embeddings")
    base.mkdir(parents=True, exist_ok=True)
    safe_name = model_name.replace("/", "_").replace("\\", "_")
    return base / f"{safe_name}_{texts_hash}.pkl"


def texts_hash(texts: Iterable[str]) -> str:
    h = hashlib.sha256()
    for t in texts:
        h.update(t.encode("utf-8"))
    return h.hexdigest()


def save_embeddings_cache(
    cache_dir: Path | None,
    model_name: str,
    texts: Iterable[str],
    embeddings: Sequence[Sequence[float]],
) -> None:
    path = _cache_path(cache_dir, model_name, texts_hash(list(texts)))
    with open(path, "wb") as f:
        pickle.dump({"texts": list(texts), "embeddings": [list(e) for e in embeddings]}, f)


def load_embeddings_cache(
    cache_dir: Path | None, model_name: str, texts: Iterable[str]
) -> Optional[List[List[float]]]:
    path = _cache_path(cache_dir, model_name, texts_hash(list(texts)))
    if not path.exists():
        return None
    try:
        with open(path, "rb") as f:
            data = pickle.load(f)
        if data.get("texts") == list(texts):
            return [list(e) for e in data.get("embeddings", [])]
    except Exception:  # noqa: BLE001
        return None
    return None
