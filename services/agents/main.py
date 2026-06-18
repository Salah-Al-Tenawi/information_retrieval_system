"""
IR Agents Service :8014

An agentic search system that autonomously selects retrieval strategies,
iteratively refines queries, and synthesises results.

Agent strategies:
  - focused   : single targeted query, standard retrieval
  - exploratory: 3 query variants → merged results (RRF)
  - comparison : query broken into sub-aspects → separate retrievals → merged

Endpoints:
  POST /agents/search   — run the full agent pipeline
  POST /agents/plan     — return the agent's plan without executing
  GET  /agents/history  — recent agent runs
"""
from __future__ import annotations

import asyncio
import re
import uuid
from datetime import datetime
from typing import Literal

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import os

app = FastAPI(title="IR Agents Service", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

RETRIEVAL_URL        = os.getenv("RETRIEVAL_URL",        "http://localhost:8003")
QUERY_REFINEMENT_URL = os.getenv("QUERY_REFINEMENT_URL", "http://localhost:8005")
INDEXING_URL         = os.getenv("INDEXING_URL",         "http://localhost:8002")
PREPROCESSING_URL    = os.getenv("PREPROCESSING_URL",    "http://localhost:8001")

_history: list[dict] = []   # last 50 agent runs


async def _preprocess(client: httpx.AsyncClient, text: str) -> str:
    """Apply the same preprocessing as documents (normalize + stem) so the
    query matches the stemmed index. Falls back to the raw text on failure."""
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


# ── Pydantic models ──────────────────────────────────────────────────────────

class AgentSearchRequest(BaseModel):
    query: str
    dataset: str
    strategy: Literal["auto", "focused", "exploratory", "comparison"] = "auto"
    model: str = "bm25"
    top_k: int = 10
    bm25_k1: float = 1.5
    bm25_b: float = 0.75


# ── Strategy helpers ─────────────────────────────────────────────────────────

def _select_strategy(query: str) -> str:
    """Rule-based strategy selector."""
    tokens = query.lower().split()
    n = len(tokens)

    # Comparison indicators
    compare_words = {"vs", "versus", "compare", "difference", "between", "or"}
    if compare_words & set(tokens):
        return "comparison"

    # Long exploratory query
    if n > 6:
        return "exploratory"

    return "focused"


def _make_variants(query: str) -> list[str]:
    """Generate 3 query variants for exploratory search."""
    tokens = query.split()
    variants = [query]

    # Broader: remove specific adjectives/adverbs
    stop_adj = {"very", "highly", "extremely", "most", "best", "top", "latest"}
    broad = " ".join(t for t in tokens if t.lower() not in stop_adj)
    if broad != query:
        variants.append(broad)

    # Narrower: add "definition" or "overview"
    variants.append(query + " overview")

    # Synonym expansion (simple rule-based)
    synonym_map = {
        "fast": "efficient", "good": "effective", "bad": "poor",
        "big": "large", "small": "small-scale",
    }
    syn_tokens = [synonym_map.get(t.lower(), t) for t in tokens]
    syn_query = " ".join(syn_tokens)
    if syn_query != query:
        variants.append(syn_query)

    return variants[:3]


def _split_aspects(query: str) -> list[str]:
    """Split a comparison query into separate sub-queries."""
    for sep in [" vs ", " versus ", " or ", " and "]:
        if sep in query.lower():
            parts = re.split(sep, query, flags=re.IGNORECASE, maxsplit=1)
            if len(parts) == 2:
                return [p.strip() for p in parts]
    # Fallback: split at comma
    if "," in query:
        return [p.strip() for p in query.split(",", 1)]
    return [query]


def _rrf_merge(result_lists: list[list[dict]], k: int = 60,
               top_k: int = 10) -> list[dict]:
    scores: dict[str, float] = {}
    meta: dict[str, dict] = {}
    for results in result_lists:
        for rank, doc in enumerate(results, start=1):
            did = doc["doc_id"]
            scores[did] = scores.get(did, 0.0) + 1.0 / (k + rank)
            meta[did] = doc
    merged = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:top_k]
    return [{**meta[did], "score": round(s, 6), "rank": i + 1}
            for i, (did, s) in enumerate(merged)]


# ── Core retrieval ────────────────────────────────────────────────────────────

async def _single_retrieve(client: httpx.AsyncClient, query: str,
                            req: AgentSearchRequest) -> list[dict]:
    try:
        query = await _preprocess(client, query)
        resp = await client.post(
            f"{RETRIEVAL_URL}/search",
            json={
                "query":   query,
                "dataset": req.dataset,
                "model":   req.model,
                "top_k":   req.top_k,
                "bm25_k1": req.bm25_k1,
                "bm25_b":  req.bm25_b,
            },
            timeout=30.0,
        )
        if resp.status_code == 200:
            return resp.json().get("results", [])
    except Exception:
        pass
    return []


async def _enrich(client: httpx.AsyncClient,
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
    except Exception:
        pass
    return results


async def _refine_query(client: httpx.AsyncClient, query: str) -> str:
    try:
        resp = await client.post(
            f"{QUERY_REFINEMENT_URL}/refine",
            json={"query": query, "correct_spelling": True,
                  "expand_synonyms": False, "record_history": False},
            timeout=5.0,
        )
        if resp.status_code == 200:
            return resp.json().get("refined", query)
    except Exception:
        pass
    return query


# ── Agent execution ───────────────────────────────────────────────────────────

async def _run_agent(req: AgentSearchRequest) -> dict:
    strategy = req.strategy if req.strategy != "auto" else _select_strategy(req.query)
    run_id = str(uuid.uuid4())[:8]
    steps: list[dict] = []

    async with httpx.AsyncClient(timeout=30.0) as client:
        # Step 1: query refinement
        refined = await _refine_query(client, req.query)
        if refined != req.query:
            steps.append({"step": "query_refinement",
                          "original": req.query, "refined": refined})

        # Step 2: retrieve according to strategy
        if strategy == "focused":
            results = await _single_retrieve(client, refined, req)
            steps.append({"step": "focused_retrieval", "query": refined,
                          "num_results": len(results)})

        elif strategy == "exploratory":
            variants = _make_variants(refined)
            steps.append({"step": "variant_generation", "variants": variants})
            all_results = await asyncio.gather(
                *[_single_retrieve(client, v, req) for v in variants]
            )
            results = _rrf_merge(list(all_results), top_k=req.top_k)
            steps.append({"step": "rrf_fusion",
                          "num_variants": len(variants),
                          "merged_results": len(results)})

        else:  # comparison
            aspects = _split_aspects(refined)
            steps.append({"step": "aspect_decomposition", "aspects": aspects})
            all_results = await asyncio.gather(
                *[_single_retrieve(client, a, req) for a in aspects]
            )
            results = _rrf_merge(list(all_results), top_k=req.top_k)
            steps.append({"step": "aspect_merge",
                          "num_aspects": len(aspects),
                          "merged_results": len(results)})

        # Step 3: enrich
        results = await _enrich(client, req.dataset, results)

    summary = (
        f"Agent used '{strategy}' strategy. "
        f"Retrieved {len(results)} documents from dataset '{req.dataset}'."
    )

    run = {
        "run_id": run_id,
        "query": req.query,
        "strategy": strategy,
        "steps": steps,
        "results": results,
        "summary": summary,
        "timestamp": datetime.now().isoformat(),
    }
    _history.insert(0, {k: v for k, v in run.items() if k != "results"})
    if len(_history) > 50:
        _history.pop()

    return run


# ── Endpoints ────────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    return {"status": "ok", "service": "agents"}


@app.post("/agents/search")
async def agent_search(req: AgentSearchRequest):
    return await _run_agent(req)


@app.post("/agents/plan")
def agent_plan(req: AgentSearchRequest):
    strategy = req.strategy if req.strategy != "auto" else _select_strategy(req.query)
    plan: list[str] = []

    plan.append(f"1. Refine query via QueryRefinement service")
    if strategy == "focused":
        plan.append("2. Single retrieval with refined query")
    elif strategy == "exploratory":
        variants = _make_variants(req.query)
        plan.append(f"2. Generate {len(variants)} query variants: {variants}")
        plan.append("3. Retrieve for each variant in parallel")
        plan.append("4. Merge results using Reciprocal Rank Fusion (RRF)")
    else:
        aspects = _split_aspects(req.query)
        plan.append(f"2. Decompose into {len(aspects)} aspects: {aspects}")
        plan.append("3. Retrieve for each aspect in parallel")
        plan.append("4. Merge results using Reciprocal Rank Fusion (RRF)")
    plan.append("5. Enrich results with titles + snippets")

    return {"query": req.query, "selected_strategy": strategy, "plan": plan}


@app.get("/agents/history")
def agent_history(limit: int = 20):
    return {"runs": _history[:limit], "total": len(_history)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8014)
