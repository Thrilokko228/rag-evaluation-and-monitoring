"""RAG evaluation module.

Implements RAGAS-compatible metric definitions where practical, clearly
distinguishing genuine metric calculations from lightweight proxies. Never
fabricates scores.

Metrics:
1. Context Precision (proxy - hit rate of relevant retrieved chunks)
2. Context Recall (proxy - fraction of reference contexts retrieved)
3. Answer Relevance (proxy - answer-question similarity)
4. Faithfulness (proxy - claim-support vs retrieved evidence)
5. Retrieval latency
6. Answer generation latency
"""

from __future__ import annotations

import csv
import io
import time
from dataclasses import asdict, dataclass, field
from typing import Optional

from backend.hallucination import HallucinationAnalyzer
from backend.embeddings import EmbeddingModel
from backend.llm_service import OllamaService, build_grounded_prompt
from backend.retrieval import Retriever
from backend.vector_store import VectorStore


@dataclass
class EvalRow:
    question: str
    reference: str
    reference_contexts: Optional[str] = None
    ground_truth: Optional[str] = None
    # outputs
    answer: str = ""
    retrieved_contexts: list[str] = field(default_factory=list)
    retrieval_latency_ms: float = 0.0
    generation_latency_ms: float = 0.0
    context_precision: float = 0.0
    context_recall: float = 0.0
    answer_relevance: float = 0.0
    faithfulness: float = 0.0


@dataclass
class EvaluationResult:
    dataset_name: str
    num_questions: int
    embedding_model: str
    llm_model: str
    chunk_size: int
    chunk_overlap: int
    top_k: int
    rows: list[EvalRow] = field(default_factory=list)
    averages: dict = field(default_factory=dict)
    timestamp: str = ""

    def to_csv(self) -> str:
        output = io.StringIO()
        writer = csv.writer(output)
        header = [
            "question", "reference", "reference_contexts", "ground_truth",
            "answer", "retrieved_contexts", "retrieval_latency_ms",
            "generation_latency_ms", "context_precision", "context_recall",
            "answer_relevance", "faithfulness",
        ]
        writer.writerow(header)
        for r in self.rows:
            writer.writerow([
                r.question, r.reference, r.reference_contexts or "", r.ground_truth or "",
                r.answer, " || ".join(r.retrieved_contexts), r.retrieval_latency_ms,
                r.generation_latency_ms, r.context_precision, r.context_recall,
                r.answer_relevance, r.faithfulness,
            ])
        return output.getvalue()


class Evaluator:
    def __init__(
        self,
        vector_store: VectorStore,
        embedding_model: EmbeddingModel,
        llm_service: OllamaService,
        retriever: Optional[Retriever] = None,
        top_k: int = 5,
    ) -> None:
        self.vector_store = vector_store
        self.embedding_model = embedding_model
        self.llm_service = llm_service
        self.retriever = retriever or Retriever(vector_store, embedding_model, top_k=top_k)
        self.top_k = top_k
        self.hallucination = HallucinationAnalyzer(embedding_model)

    # ------------------------------------------------------------------
    # CSV loading
    # ------------------------------------------------------------------
    @staticmethod
    def load_csv(file_bytes: bytes) -> list[dict]:
        """Load evaluation dataset from CSV bytes. Validates required columns."""
        # utf-8-sig strips a leading BOM; strip any residual BOM chars too.
        text = file_bytes.decode("utf-8-sig").lstrip("\ufeff")
        reader = csv.DictReader(io.StringIO(text))
        if reader.fieldnames is None:
            raise ValueError("CSV file is empty or has no header row.")
        fieldnames = [f.strip().lstrip("\ufeff") for f in reader.fieldnames]
        missing = [c for c in ("question", "reference") if c not in fieldnames]
        if missing:
            raise ValueError(
                f"CSV is missing required columns: {', '.join(missing)}. "
                f"Found: {', '.join(fieldnames)}"
            )
        rows = []
        for row in reader:
            rows.append({k.strip() if k else k: (v or "") for k, v in row.items()})
        return rows

    @staticmethod
    def example_csv() -> str:
        """Return an example evaluation CSV as a string."""
        return (
            "question,reference,reference_contexts,ground_truth\n"
            "What is the capital of France?,Paris,The capital of France is Paris.,Paris\n"
            "Who wrote Romeo and Juliet?,William Shakespeare,Romeo and Juliet was written by William Shakespeare.,William Shakespeare\n"
            "What is the largest planet?,Jupiter,Jupiter is the largest planet in the solar system.,Jupiter\n"
        )

    # ------------------------------------------------------------------
    # Run evaluation
    # ------------------------------------------------------------------
    def run(
        self,
        rows: list[dict],
        dataset_name: str = "dataset",
        chunk_size: int = 500,
        chunk_overlap: int = 50,
    ) -> EvaluationResult:
        result = EvaluationResult(
            dataset_name=dataset_name,
            num_questions=len(rows),
            embedding_model=self.embedding_model.provider,
            llm_model=self.llm_service.default_model,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            top_k=self.top_k,
            timestamp=time.strftime("%Y-%m-%d %H:%M:%S"),
        )

        for row in rows:
            question = row.get("question", "").strip()
            reference = row.get("reference", "").strip()
            if not question:
                continue

            t0 = time.perf_counter()
            retrieval = self.retriever.retrieve(question, top_k=self.top_k)
            retrieval_latency_ms = (time.perf_counter() - t0) * 1000.0

            contexts = [r.text for r in retrieval.results]
            context_sources = [
                {
                    "document_name": r.document_name,
                    "page_number": r.page_number,
                    "text": r.text,
                }
                for r in retrieval.results
            ]

            # Generate answer
            if retrieval.results:
                prompt = build_grounded_prompt(question, context_sources)
                gen = self.llm_service.generate(prompt=prompt)
            else:
                gen = OllamaService.evidence_only_answer(question, [])
            generation_latency_ms = gen.latency_ms

            # ---- Metric calculations (proxies, clearly labeled) ----
            # Context Precision: fraction of retrieved chunks that are relevant
            # (proxy: similarity >= threshold). Not genuine RAGAS.
            context_precision = self._context_precision(retrieval.results)

            # Context Recall: fraction of reference contexts found in retrieval
            context_recall = self._context_recall(reference, contexts)

            # Answer Relevance: cosine similarity(answer, question) proxy
            answer_relevance = self._answer_relevance(question, gen.answer)

            # Faithfulness: claim-support vs evidence (proxy)
            faith_result = self.hallucination.analyze(
                question, gen.answer, contexts, context_sources
            )
            faithfulness = faith_result.faithfulness_score

            erow = EvalRow(
                question=question,
                reference=reference,
                reference_contexts=row.get("reference_contexts") or None,
                ground_truth=row.get("ground_truth") or None,
                answer=gen.answer,
                retrieved_contexts=contexts,
                retrieval_latency_ms=round(retrieval_latency_ms, 2),
                generation_latency_ms=round(generation_latency_ms, 2),
                context_precision=round(context_precision, 4),
                context_recall=round(context_recall, 4),
                answer_relevance=round(answer_relevance, 4),
                faithfulness=round(faithfulness, 4),
            )
            result.rows.append(erow)

        result.averages = self._averages(result.rows)
        return result

    # ------------------------------------------------------------------
    # Metric implementations
    # ------------------------------------------------------------------
    def _context_precision(self, results) -> float:
        """Proxy: fraction of retrieved chunks above similarity threshold."""
        if not results:
            return 0.0
        threshold = 0.3
        hits = sum(1 for r in results if r.similarity >= threshold)
        return hits / len(results)

    def _context_recall(self, reference: str, contexts: list[str]) -> float:
        """Proxy: does retrieved evidence cover key reference terms?"""
        if not reference or not contexts:
            return 0.0
        ref_terms = set(reference.lower().split())
        joined = " ".join(contexts).lower()
        if not ref_terms:
            return 0.0
        covered = sum(1 for t in ref_terms if t in joined)
        return covered / len(ref_terms)

    def _answer_relevance(self, question: str, answer: str) -> float:
        """Proxy: cosine similarity between question and answer embeddings."""
        if not answer:
            return 0.0
        q_emb = self.embedding_model.encode_one(question)
        a_emb = self.embedding_model.encode_one(answer)
        return self.embedding_model.similarity(q_emb, a_emb)

    @staticmethod
    def _averages(rows: list[EvalRow]) -> dict:
        if not rows:
            return {}
        n = len(rows)
        return {
            "context_precision": round(sum(r.context_precision for r in rows) / n, 4),
            "context_recall": round(sum(r.context_recall for r in rows) / n, 4),
            "answer_relevance": round(sum(r.answer_relevance for r in rows) / n, 4),
            "faithfulness": round(sum(r.faithfulness for r in rows) / n, 4),
            "avg_retrieval_latency_ms": round(
                sum(r.retrieval_latency_ms for r in rows) / n, 2
            ),
            "avg_generation_latency_ms": round(
                sum(r.generation_latency_ms for r in rows) / n, 2
            ),
        }
