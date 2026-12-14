"""Hallucination / faithfulness analysis.

Compares generated answer claims against retrieved evidence. Labels results
as 'potentially unsupported' vs 'confirmed hallucination' and reports a
faithfulness score with its calculation method clearly documented.

Automated checks cannot guarantee zero hallucinations.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

from backend.embeddings import EmbeddingModel


@dataclass
class ClaimAnalysis:
    claim: str
    supported: bool
    supporting_evidence: list[str] = field(default_factory=list)
    missing_evidence: list[str] = field(default_factory=list)
    similarity_to_evidence: float = 0.0


@dataclass
class HallucinationResult:
    question: str
    answer: str
    faithfulness_score: float  # 0..1, fraction of claims supported
    calculation_method: str
    claims: list[ClaimAnalysis] = field(default_factory=list)
    unsupported_claims: list[ClaimAnalysis] = field(default_factory=list)
    confirmed_hallucinations: list[ClaimAnalysis] = field(default_factory=list)
    note: str = ""


class HallucinationAnalyzer:
    def __init__(self, embedding_model: Optional[EmbeddingModel] = None) -> None:
        self.embedding_model = embedding_model or EmbeddingModel()

    # ------------------------------------------------------------------
    # Analysis
    # ------------------------------------------------------------------
    def analyze(
        self,
        question: str,
        answer: str,
        evidence_passages: list[str],
        evidence_sources: Optional[list[dict]] = None,
    ) -> HallucinationResult:
        """Split answer into claims and check each against evidence."""
        evidence_sources = evidence_sources or []
        claims = self._split_claims(answer)

        # Embed evidence once
        evidence_embeddings = (
            self.embedding_model.encode(evidence_passages) if evidence_passages else []
        )
        answer_embedding = self.embedding_model.encode_one(answer)

        claim_analyses: list[ClaimAnalysis] = []
        for claim in claims:
            claim_emb = self.embedding_model.encode_one(claim)
            best_sim = 0.0
            best_evidence = ""
            if evidence_embeddings:
                sims = self.embedding_model.similarity(claim_emb, evidence_embeddings[0])
                # compare against each evidence passage
                for i, ev_emb in enumerate(evidence_embeddings):
                    s = self.embedding_model.similarity(claim_emb, ev_emb)
                    if s > best_sim:
                        best_sim = s
                        best_evidence = evidence_passages[i]

            # Heuristic threshold: claim considered supported if it closely
            # matches retrieved evidence. This is a proxy, not a guarantee.
            supported = best_sim >= 0.65
            claim_analyses.append(
                ClaimAnalysis(
                    claim=claim,
                    supported=supported,
                    supporting_evidence=[best_evidence] if supported else [],
                    missing_evidence=[] if supported else [claim],
                    similarity_to_evidence=best_sim,
                )
            )

        supported_count = sum(1 for c in claim_analyses if c.supported)
        total = len(claim_analyses)
        faithfulness = (supported_count / total) if total else 1.0

        unsupported = [c for c in claim_analyses if not c.supported]
        # 'Confirmed hallucination' = unsupported claim that contradicts evidence
        # (conservative: we only flag unsupported; true confirmation requires
        #  an LLM judge or human review, so we keep confirmed empty by default).
        confirmed = []  # type: ignore[assignment]

        result = HallucinationResult(
            question=question,
            answer=answer,
            faithfulness_score=round(faithfulness, 4),
            calculation_method=(
                "faithfulness = (# claims supported by retrieved evidence) / (# total claims). "
                "A claim is 'supported' if its embedding cosine-similarity to the best-matching "
                "retrieved passage >= 0.65. This is a lightweight proxy, not a guarantee."
            ),
            claims=claim_analyses,
            unsupported_claims=unsupported,
            confirmed_hallucinations=confirmed,
            note=(
                "Automated checks cannot guarantee zero hallucinations. "
                "Unsupported claims are flagged for review; 'confirmed hallucination' "
                "requires LLM-judge or human verification."
            ),
        )
        return result

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _split_claims(text: str) -> list[str]:
        """Crude sentence splitter for claim-level analysis."""
        if not text:
            return []
        # Split on sentence boundaries
        parts = re.split(r"(?<=[.!?])\s+", text.strip())
        claims = [p.strip() for p in parts if len(p.strip()) > 3]
        return claims or [text.strip()]
