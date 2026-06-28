"""
Retrieval-Augmented Generation (RAG) Service :8013

Pipeline:
  1. Retrieve top-k documents from the Retrieval service
  2. Fetch snippets from the Indexing document store
  3. Build a context prompt from the retrieved passages
  4. Generate an answer using flan-t5-base (downloads ~1 GB on first use)
     Falls back to extractive summarisation if transformers unavailable.

Endpoints:
  POST /rag/query   — full RAG pipeline (retrieve + generate)
  POST /rag/context — retrieve context only (no generation)
  GET  /rag/status  — model load status
"""
from __future__ import annotations

import os
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="RAG Service", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

RETRIEVAL_URL     = os.getenv("RETRIEVAL_URL", "http://localhost:8003")
INDEXING_URL      = os.getenv("INDEXING_URL",  "http://localhost:8002")
PREPROCESSING_URL = os.getenv("PREPROCESSING_URL", "http://localhost:8001")


async def _preprocess(client: httpx.AsyncClient, text: str) -> str:
    """Stem the query the same way documents were indexed so it matches the
    inverted index. Falls back to the raw text on failure."""
    try:
        resp = await client.post(
            f"{PREPROCESSING_URL}/process",
            json={"text": text, "use_stemming": True, "use_lemmatization": False},
            timeout=10.0,
        )
        if resp.status_code == 200:
            return resp.json()["processed"] or text
    except Exception:
        pass
    return text

_generator = None   # lazy-loaded (tokenizer, model) tuple
_generator_error: str | None = None
_GEN_MODEL = "google/flan-t5-base"


# ── Generator (lazy) ─────────────────────────────────────────────────────────

def _get_generator():
    """Load flan-t5-base directly via AutoModelForSeq2SeqLM (not the pipeline task
    registry — newer transformers dropped the "text2text-generation" task).
    Works fully offline from the local HF cache."""
    global _generator, _generator_error
    if _generator is not None:
        return _generator
    if _generator_error:
        return None
    try:
        from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
        tokenizer = AutoTokenizer.from_pretrained(_GEN_MODEL)
        model = AutoModelForSeq2SeqLM.from_pretrained(_GEN_MODEL)
        model.eval()
        _generator = (tokenizer, model)
        return _generator
    except Exception as exc:
        _generator_error = str(exc)
        return None


def _extractive_answer(question: str, passages: list[str]) -> str:
    """Fallback: return the most relevant sentence from passages."""
    q_terms = set(question.lower().split())
    best_sent = ""
    best_score = -1
    for passage in passages:
        for sentence in passage.split(". "):
            terms = set(sentence.lower().split())
            score = len(q_terms & terms) / max(len(q_terms), 1)
            if score > best_score:
                best_score = score
                best_sent = sentence
    return best_sent.strip() or passages[0][:200] if passages else "No answer found."


def _generate_answer(question: str, context: str) -> tuple[str, str]:
    """Return (answer, method)."""
    gen = _get_generator()
    if gen is not None:
        import re, torch
        tokenizer, model = gen
        # Clean the retrieved context. The passages arrive as "[Title] snippet",
        # and debate transcripts are full of markers ([1], P1), Round II, urls...).
        # Strip EVERY bracketed segment — otherwise the model just echoes the
        # "[Title]" prefixes back instead of synthesising an answer.
        clean = re.sub(r"\[[^\]]*\]|https?://\S+|\b[PC]\d\)|Round\s*\d+", " ", context)
        clean = re.sub(r"\s+", " ", clean).strip()
        prompt = (
            "Answer the question using only the information in the context below. "
            "Write 2-3 complete sentences in your own words. Do not copy titles or "
            "list items, and do not repeat the question.\n\n"
            f"Context: {clean[:1500]}\n\n"
            f"Question: {question}\n\nAnswer:"
        )
        inputs = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=512)
        with torch.no_grad():
            output_ids = model.generate(
                **inputs,
                max_new_tokens=160,
                min_new_tokens=25,          # avoid 1-token "[A]" garbage
                num_beams=4,                # beam search → more coherent
                no_repeat_ngram_size=3,
                repetition_penalty=1.3,     # discourage echoing the same phrases
                early_stopping=True,
            )
        answer = tokenizer.decode(output_ids[0], skip_special_tokens=True).strip()
        return answer, "flan-t5-base"
    # Fallback
    answer = _extractive_answer(question, [context])
    return answer, "extractive"


# ── Pydantic models ──────────────────────────────────────────────────────────

class RAGRequest(BaseModel):
    query: str
    dataset: str
    model: str = "bm25"
    top_k: int = 5
    bm25_k1: float = 1.5
    bm25_b: float = 0.75


class ContextRequest(BaseModel):
    query: str
    dataset: str
    model: str = "bm25"
    top_k: int = 5


# ── Helpers ──────────────────────────────────────────────────────────────────

async def _retrieve(client: httpx.AsyncClient, req: RAGRequest) -> list[dict]:
    processed = await _preprocess(client, req.query)
    resp = await client.post(
        f"{RETRIEVAL_URL}/search",
        json={
            "query":   processed,
            "dataset": req.dataset,
            "model":   req.model,
            "top_k":   req.top_k,
            "bm25_k1": req.bm25_k1,
            "bm25_b":  req.bm25_b,
        },
        timeout=30.0,
    )
    if resp.status_code != 200:
        raise HTTPException(502, f"Retrieval error: {resp.text}")
    return resp.json().get("results", [])


async def _fetch_snippets(client: httpx.AsyncClient,
                          dataset: str, results: list[dict]) -> list[dict]:
    doc_ids = [r["doc_id"] for r in results]
    try:
        resp = await client.post(
            f"{INDEXING_URL}/documents/batch",
            params={"dataset": dataset},
            json=doc_ids,
            timeout=10.0,
        )
        if resp.status_code == 200:
            docs = {d["doc_id"]: d for d in resp.json()}
            for r in results:
                info = docs.get(r["doc_id"], {})
                r["title"]   = info.get("title",   r["doc_id"])
                r["snippet"] = info.get("snippet", "")
                # Full document text — used to build the generation context.
                # The 200-char snippet is often just the debate intro ("this is
                # a controversial topic…") with no actual arguments to ground on.
                r["content"] = info.get("content", "") or info.get("snippet", "")
    except Exception:
        pass
    return results


# ── Endpoints ────────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    gen_status = "loaded" if _generator else ("error" if _generator_error else "not_loaded")
    return {"status": "ok", "service": "rag", "generator": gen_status}


@app.get("/rag/status")
def rag_status():
    if _generator:
        return {"generator": "flan-t5-base", "status": "ready"}
    if _generator_error:
        return {"generator": "unavailable", "error": _generator_error,
                "fallback": "extractive"}
    return {"generator": "not_loaded_yet", "note": "loads on first /rag/query call"}


@app.post("/rag/context")
async def get_context(req: ContextRequest):
    async with httpx.AsyncClient(timeout=30.0) as client:
        results = await _retrieve(
            client,
            RAGRequest(query=req.query, dataset=req.dataset,
                       model=req.model, top_k=req.top_k),
        )
        results = await _fetch_snippets(client, req.dataset, results)

    passages = [
        f"[{r.get('title', r['doc_id'])}] {r.get('snippet', '')}"
        for r in results if r.get("snippet")
    ]
    return {
        "query": req.query,
        "sources": results,
        "context_passages": passages,
        "num_passages": len(passages),
    }


@app.post("/rag/query")
async def rag_query(req: RAGRequest):
    async with httpx.AsyncClient(timeout=30.0) as client:
        results = await _retrieve(client, req)
        results = await _fetch_snippets(client, req.dataset, results)

    # Build the generation context from the FULL document text (not the 200-char
    # snippet, which is usually just the intro). Cap each doc so one long debate
    # transcript doesn't crowd out the others.
    passages = [
        (r.get("content") or r.get("snippet", ""))[:600]
        for r in results if (r.get("content") or r.get("snippet"))
    ]

    if not passages:
        return {
            "query": req.query,
            "answer": "No relevant documents found.",
            "sources": results,
            "method": "none",
        }

    context = " ".join(passages)
    answer, method = _generate_answer(req.query, context)

    return {
        "query": req.query,
        "answer": answer,
        "method": method,
        "sources": results,
        "num_sources": len(results),
        "context_length": len(context),
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8013)
