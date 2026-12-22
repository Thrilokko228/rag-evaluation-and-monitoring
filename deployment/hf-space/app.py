from __future__ import annotations

import csv
import io
import re
import time
from dataclasses import dataclass
from typing import Any

import gradio as gr
from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

APP_VERSION = "2.0.0"
MAX_FILE_BYTES = 20 * 1024 * 1024
MAX_PAGES = 300
DEFAULT_CHUNK_WORDS = 180
DEFAULT_OVERLAP = 35


@dataclass
class Chunk:
    text: str
    source: str
    page: int
    chunk_id: int


def words(text: str) -> list[str]:
    return re.findall(r"[a-zA-Z0-9_]+", text.lower())


def make_chunks(text: str, source: str, page: int, chunk_words: int, overlap: int, start_id: int) -> list[Chunk]:
    tokens = text.split()
    if not tokens:
        return []
    step = max(1, chunk_words - overlap)
    result = []
    for start in range(0, len(tokens), step):
        piece = " ".join(tokens[start:start + chunk_words]).strip()
        if piece:
            result.append(Chunk(piece, source, page, start_id + len(result)))
        if start + chunk_words >= len(tokens):
            break
    return result


def ingest_pdfs(files: list[Any] | None, chunk_words: int, overlap: int, state: dict | None):
    state = state or {"chunks": [], "documents": []}
    if not files:
        return state, "Choose one or more PDF files first.", f"Indexed documents: {len(state['documents'])} · chunks: {len(state['chunks'])}"
    if chunk_words < 40 or chunk_words > 700:
        return state, "Chunk size must be between 40 and 700 words.", ""
    if overlap < 0 or overlap >= chunk_words:
        return state, "Overlap must be smaller than chunk size.", ""
    added_docs, added_chunks, errors = [], 0, []
    existing = {d["name"] for d in state["documents"]}
    for file in files:
        path = getattr(file, "name", str(file))
        name = path.rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
        try:
            import os
            if os.path.getsize(path) > MAX_FILE_BYTES:
                raise ValueError("file exceeds 20 MB")
            if name in existing:
                errors.append(f"{name}: already indexed in this session")
                continue
            reader = PdfReader(path)
            if reader.is_encrypted:
                raise ValueError("encrypted PDFs are not supported")
            if len(reader.pages) > MAX_PAGES:
                raise ValueError(f"more than {MAX_PAGES} pages")
            doc_chunks = []
            chars = 0
            for page_no, page in enumerate(reader.pages, start=1):
                text = (page.extract_text() or "").strip()
                chars += len(text)
                doc_chunks.extend(make_chunks(text, name, page_no, int(chunk_words), int(overlap), len(state["chunks"]) + len(doc_chunks)))
            if not doc_chunks:
                raise ValueError("no extractable text; scanned PDFs need OCR")
            state["chunks"].extend(doc_chunks)
            state["documents"].append({"name": name, "pages": len(reader.pages), "chunks": len(doc_chunks), "characters": chars})
            added_docs.append(name)
            added_chunks += len(doc_chunks)
            existing.add(name)
        except Exception as exc:
            errors.append(f"{name}: {str(exc)[:220]}")
    message = f"Indexed {len(added_docs)} document(s), {added_chunks} chunks."
    if added_docs:
        message += "\n" + "\n".join(f"✓ {n}" for n in added_docs)
    if errors:
        message += "\n\nNot indexed:\n" + "\n".join(f"• {e}" for e in errors)
    summary = "\n".join(f"• {d['name']} — {d['pages']} pages · {d['chunks']} chunks" for d in state["documents"]) or "No documents indexed."
    return state, message, f"Indexed documents: {len(state['documents'])} · chunks: {len(state['chunks'])}\n{summary}"


def retrieve(question: str, chunks: list[Chunk], top_k: int = 5):
    if not chunks:
        return [], 0.0
    start = time.perf_counter()
    corpus = [c.text for c in chunks]
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english", max_features=50000, sublinear_tf=True)
    try:
        matrix = vectorizer.fit_transform(corpus + [question])
        scores = cosine_similarity(matrix[-1], matrix[:-1]).ravel()
    except ValueError:
        return [], (time.perf_counter() - start) * 1000
    indices = scores.argsort()[::-1][:max(1, min(int(top_k), 10))]
    results = [(chunks[int(i)], float(scores[int(i)])) for i in indices if scores[int(i)] > 0]
    return results, (time.perf_counter() - start) * 1000


def ask(question: str, top_k: int, state: dict | None):
    if not question or not question.strip():
        return "Enter a question.", "No retrieval performed."
    chunks = (state or {}).get("chunks", [])
    if not chunks:
        return "Upload and index at least one text-based PDF first.", "No evidence available."
    results, latency = retrieve(question.strip(), chunks, int(top_k))
    if not results:
        return "I could not find matching evidence in the indexed documents. Try different wording or upload a relevant document.\n\nGeneration mode: evidence-only (no external LLM is connected).", f"Retrieval: {latency:.1f} ms · 0 matching chunks"
    answer_parts = []
    for rank, (chunk, score) in enumerate(results, start=1):
        answer_parts.append(f"[{rank}] {chunk.text}\nSource: {chunk.source} · page {chunk.page} · TF-IDF similarity {score:.3f}")
    answer = "I do not have a connected generative LLM in this hosted free version, so I will not invent a synthesized answer. Here are the most relevant passages from your documents:\n\n" + "\n\n".join(answer_parts)
    sources = "\n".join(f"{i}. {c.source} · page {c.page} · similarity {s:.3f}" for i, (c, s) in enumerate(results, 1))
    return answer, f"Retrieved {len(results)} relevant chunk(s) · {latency:.1f} ms\n\n{sources}"


def evaluate_csv(file: Any, state: dict | None):
    chunks = (state or {}).get("chunks", [])
    if not chunks:
        return "Index documents before running evaluation."
    if not file:
        return "Upload a CSV containing question and reference columns."
    try:
        with open(file.name, "r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            if not reader.fieldnames:
                return "CSV has no header row."
            fields = {f.strip().lower(): f for f in reader.fieldnames if f}
            qcol = fields.get("question")
            rcol = fields.get("reference") or fields.get("ground_truth") or fields.get("answer")
            if not qcol or not rcol:
                return "Required CSV columns: question and reference (or ground_truth / answer)."
            rows = list(reader)
        if not rows:
            return "CSV contains no evaluation rows."
        hits, reciprocal_ranks, coverages, latencies = 0, [], [], []
        details = []
        for row_num, row in enumerate(rows, 1):
            question, reference = (row.get(qcol) or "").strip(), (row.get(rcol) or "").strip()
            if not question or not reference:
                continue
            results, latency = retrieve(question, chunks, 5)
            latencies.append(latency)
            ref_terms = set(words(reference))
            context_terms = set(words(" ".join(c.text for c, _ in results)))
            coverage = len(ref_terms & context_terms) / max(1, len(ref_terms))
            coverages.append(coverage)
            rank = 0
            for idx, (chunk, _) in enumerate(results, 1):
                if ref_terms & set(words(chunk.text)):
                    rank = idx
                    break
            reciprocal_ranks.append(1 / rank if rank else 0)
            hits += int(bool(results))
            details.append(f"{row_num}. evidence coverage={coverage:.2f} · first relevant rank={rank or 'not found'} · {latency:.1f} ms")
        n = len(coverages)
        if not n:
            return "No valid question/reference rows found."
        avg_cov = sum(coverages) / n
        mrr = sum(reciprocal_ranks) / n
        avg_latency = sum(latencies) / len(latencies)
        return (
            "EVALUATION RESULTS — TF-IDF retrieval baseline\n"
            f"Valid questions: {n}\n"
            f"Evidence term coverage (lexical proxy): {avg_cov:.3f}\n"
            f"Mean reciprocal rank (lexical relevance proxy): {mrr:.3f}\n"
            f"Questions with at least one retrieved chunk: {hits}/{n}\n"
            f"Mean retrieval latency: {avg_latency:.1f} ms\n\n"
            "IMPORTANT: These are transparent lexical retrieval metrics, not RAGAS scores, not semantic faithfulness, and not an LLM answer-quality evaluation.\n\n"
            "Per-question results:\n" + "\n".join(details)
        )
    except Exception as exc:
        return f"Could not evaluate CSV: {str(exc)[:300]}"


def clear_session():
    return {"chunks": [], "documents": []}, "Session cleared. Uploaded documents and index are removed from this session.", "Indexed documents: 0 · chunks: 0"


with gr.Blocks(title="THRILOK AI · Agentic RAG & Evaluation Studio", theme=gr.themes.Soft(primary_hue="indigo", neutral_hue="slate")) as demo:
    state = gr.State({"chunks": [], "documents": []})
    gr.Markdown(
        "# THRILOK AI · RAG / LAB\n"
        "### Agentic RAG & Evaluation Studio\n"
        "A practical, free CPU baseline for PDF ingestion, retrieval inspection, evidence-grounded answers, and transparent evaluation. "
        "**Hosted mode uses TF-IDF retrieval and evidence-only answers; no hosted LLM or fake RAGAS scores.**"
    )
    with gr.Row():
        doc_count = gr.Textbox(label="Knowledge base status", value="Indexed documents: 0 · chunks: 0", interactive=False, scale=2)
        clear_btn = gr.Button("Clear session", variant="stop", scale=1)
    with gr.Tab("1 · Knowledge base"):
        files = gr.File(label="Upload PDF documents (max 20 MB each; text-based PDFs)", file_count="multiple", file_types=[".pdf"], type="filepath")
        with gr.Row():
            chunk_size = gr.Slider(40, 700, value=DEFAULT_CHUNK_WORDS, step=10, label="Chunk size (words)")
            overlap = gr.Slider(0, 150, value=DEFAULT_OVERLAP, step=5, label="Chunk overlap (words)")
        ingest_btn = gr.Button("Extract, chunk & index", variant="primary")
        ingest_status = gr.Textbox(label="Ingestion report", lines=7, interactive=False)
        document_list = gr.Textbox(label="Indexed documents in this session", lines=6, interactive=False)
    with gr.Tab("2 · RAG chat & retrieval"):
        question = gr.Textbox(label="Question", placeholder="Ask something answered by your uploaded PDFs...", lines=2)
        top_k = gr.Slider(1, 10, value=5, step=1, label="Top-k retrieved chunks")
        ask_btn = gr.Button("Retrieve evidence", variant="primary")
        answer = gr.Markdown()
        retrieval_report = gr.Textbox(label="Retrieval trace", lines=7, interactive=False)
    with gr.Tab("3 · Evaluation"):
        gr.Markdown(
            "Upload a CSV with **question** and **reference** columns (or **ground_truth** / **answer**). "
            "The baseline reports lexical evidence coverage and reciprocal rank. These are retrieval proxies, not RAGAS or LLM-as-judge metrics."
        )
        eval_file = gr.File(label="Evaluation CSV", file_types=[".csv"], type="filepath")
        eval_btn = gr.Button("Run retrieval evaluation", variant="primary")
        eval_result = gr.Textbox(label="Evaluation report", lines=18, interactive=False)
    with gr.Tab("4 · Methodology & limitations"):
        gr.Markdown(
            "### Hosted free baseline\n"
            "- PDF text extraction with pypdf; page numbers are preserved.\n"
            "- Word-window chunking with configurable overlap.\n"
            "- TF-IDF unigram/bigram retrieval with cosine similarity.\n"
            "- Evidence-only responses with document/page citations.\n"
            "- CSV evaluation with lexical coverage and reciprocal-rank proxies.\n\n"
            "### Not included in hosted mode\n"
            "- No Ollama access from this cloud Space.\n"
            "- No generative LLM, LangGraph agent, cross-encoder reranker, or RAGAS judge.\n"
            "- No persistent storage: uploaded files and index are session-scoped and are cleared when the session resets.\n"
            "- Scanned PDFs need OCR and are not supported by this baseline.\n\n"
            "### Privacy\n"
            "Files are processed by this Hugging Face Space during your session. Do not upload confidential, patient, or regulated documents to this public demo. "
            "For private data, use the local deployment in the GitHub repository."
        )
    ingest_btn.click(ingest_pdfs, [files, chunk_size, overlap, state], [state, ingest_status, document_list]).then(
        lambda s: f"Indexed documents: {len((s or {}).get('documents', []))} · chunks: {len((s or {}).get('chunks', []))}", state, doc_count
    )
    ask_btn.click(ask, [question, top_k, state], [answer, retrieval_report])
    eval_btn.click(evaluate_csv, [eval_file, state], eval_result)
    clear_btn.click(clear_session, outputs=[state, ingest_status, doc_count]).then(lambda: "No documents indexed.", None, document_list)

demo.queue(default_concurrency_limit=2)
if __name__ == "__main__":
    demo.launch()
