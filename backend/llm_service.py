"""LLM service: Ollama client with evidence-only fallback."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from typing import Optional

import requests

from config import (
    DEFAULT_LLM_MODEL,
    OLLAMA_BASE_URL,
    OLLAMA_CONNECT_TIMEOUT,
    OLLAMA_REQUEST_TIMEOUT,
)


@dataclass
class GenerationResponse:
    answer: str
    model: str
    provider: str  # 'ollama' | 'evidence-only'
    latency_ms: float
    success: bool
    error: Optional[str] = None
    tokens_in: Optional[int] = None
    tokens_out: Optional[int] = None


class OllamaService:
    def __init__(
        self,
        base_url: str = OLLAMA_BASE_URL,
        default_model: str = DEFAULT_LLM_MODEL,
        connect_timeout: float = OLLAMA_CONNECT_TIMEOUT,
        request_timeout: float = OLLAMA_REQUEST_TIMEOUT,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.default_model = default_model
        self.connect_timeout = connect_timeout
        self.request_timeout = request_timeout

    # ------------------------------------------------------------------
    # Connection
    # ------------------------------------------------------------------
    def is_available(self) -> tuple[bool, Optional[str]]:
        """Return (available, error_message)."""
        try:
            resp = requests.get(
                f"{self.base_url}/api/tags",
                timeout=self.connect_timeout,
            )
            if resp.status_code == 200:
                return True, None
            return False, f"Ollama returned HTTP {resp.status_code}"
        except requests.RequestException as exc:  # noqa: BLE001
            return False, str(exc)

    def list_models(self) -> list[str]:
        try:
            resp = requests.get(f"{self.base_url}/api/tags", timeout=self.connect_timeout)
            resp.raise_for_status()
            data = resp.json()
            return [m.get("name", "") for m in data.get("models", []) if m.get("name")]
        except Exception:  # noqa: BLE001
            return []

    def is_model_available(self, model: str) -> bool:
        return model in self.list_models()

    # ------------------------------------------------------------------
    # Generation
    # ------------------------------------------------------------------
    def generate(
        self,
        prompt: str,
        model: Optional[str] = None,
        system: Optional[str] = None,
        temperature: float = 0.2,
    ) -> GenerationResponse:
        model = model or self.default_model
        start = time.perf_counter()
        try:
            payload = {
                "model": model,
                "prompt": prompt,
                "system": system,
                "stream": False,
                "options": {"temperature": temperature},
            }
            resp = requests.post(
                f"{self.base_url}/api/generate",
                json=payload,
                timeout=self.request_timeout,
            )
            resp.raise_for_status()
            data = resp.json()
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            return GenerationResponse(
                answer=data.get("response", ""),
                model=model,
                provider="ollama",
                latency_ms=elapsed_ms,
                success=True,
                tokens_in=data.get("prompt_eval_count"),
                tokens_out=data.get("eval_count"),
            )
        except requests.RequestException as exc:  # noqa: BLE001
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            return GenerationResponse(
                answer="",
                model=model,
                provider="ollama",
                latency_ms=elapsed_ms,
                success=False,
                error=str(exc),
            )

    # ------------------------------------------------------------------
    # Evidence-only fallback (no LLM)
    # ------------------------------------------------------------------
    @staticmethod
    def evidence_only_answer(question: str, context_passages: list[str]) -> GenerationResponse:
        """Build an answer strictly from retrieved context, no LLM.

        Used when Ollama is unavailable. Clearly indicates it is a fallback.
        """
        start = time.perf_counter()
        if not context_passages:
            answer = (
                "[Evidence-only fallback] The answer cannot be found in the "
                "uploaded documents. Ollama is also unavailable, so no LLM "
                "generation was performed."
            )
        else:
            joined = "\n\n".join(f"[{i+1}] {p}" for i, p in enumerate(context_passages))
            answer = (
                "[Evidence-only fallback] Ollama is unavailable. Based on the "
                "retrieved document evidence:\n\n" + joined
            )
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        return GenerationResponse(
            answer=answer,
            model="evidence-only",
            provider="evidence-only",
            latency_ms=elapsed_ms,
            success=True,
        )


# System prompt that instructs evidence-only grounded answering.
DEFAULT_SYSTEM_PROMPT = """You are a careful document-grounded assistant. Answer the user's question
using ONLY the retrieved evidence provided below. Do not use outside knowledge.
If the answer cannot be fully supported by the retrieved evidence, say so
explicitly and state what is missing. Never fabricate citations, page numbers,
or document names. When you cite evidence, reference the document name and page
number.

Retrieved evidence:
{context}

Question: {question}

Answer:"""


def build_grounded_prompt(question: str, context_passages: list[str]) -> str:
    context = "\n\n".join(
        f"[{i+1}] Document: {p.get('document_name','?')}, Page: {p.get('page_number','?')}\n{p.get('text','')}"
        for i, p in enumerate(context_passages)
    )
    return DEFAULT_SYSTEM_PROMPT.format(context=context, question=question)
