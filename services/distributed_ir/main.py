"""
Distributed IR Service :8012

Simulates a distributed retrieval system by partitioning the document
collection into shards and searching them in parallel.

Architecture:
  - Shard nodes = instances of the Retrieval service (can be the same node
    with different dataset "slices", or genuinely different hosts)
  - Merger = this service; collects partial results and merges via RRF or
    score-based fusion

Endpoints:
  POST /shards/register  — register a shard (url + shard_id)
  GET  /shards           — list registered shards
  POST /search           — distributed search across all shards
  POST /search/shard/{id} — search a single shard directly
  DELETE /shards/{id}
"""
from __future__ import annotations

import asyncio
import os
from typing import Literal

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="Distributed IR Service", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# Default: treat the local retrieval service as a single shard
_DEFAULT_RETRIEVAL_URL = os.getenv("RETRIEVAL_URL", "http://localhost:8003")
PREPROCESSING_URL      = os.getenv("PREPROCESSING_URL", "http://localhost:8001")


async def _preprocess(client: httpx.AsyncClient, text: str) -> str:
    """Stem the query to match the stemmed shard indexes. Falls back to raw."""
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

# shard_id -> {url, dataset, name}
_shards: dict[str, dict] = {
    "shard_0": {
        "shard_id": "shard_0",
        "name": "Primary Shard",
        "retrieval_url": _DEFAULT_RETRIEVAL_URL,
        "dataset": None,   # uses request dataset
    }
}


# ── Pydantic models ──────────────────────────────────────────────────────────

class ShardConfig(BaseModel):
    shard_id: str
    name: str = ""
    retrieval_url: str
    dataset: str | None = None   # if None, use the query's dataset


class DistributedSearchRequest(BaseModel):
    query: str
    dataset: str
    model: str = "bm25"
    top_k: int = 10
    bm25_k1: float = 1.5
    bm25_b: float = 0.75
    fusion: Literal["rrf", "score"] = "rrf"
    rrf_k: int = 60


# ── Helpers ──────────────────────────────────────────────────────────────────

async def _search_shard(client: httpx.AsyncClient, shard: dict,
                        req: DistributedSearchRequest) -> list[dict]:
    dataset = shard["dataset"] or req.dataset
    try:
        resp = await client.post(
            f"{shard['retrieval_url']}/search",
            json={
                "query":   req.query,
                "dataset": dataset,
                "model":   req.model,
                "top_k":   req.top_k,
                "bm25_k1": req.bm25_k1,
                "bm25_b":  req.bm25_b,
            },
            timeout=30.0,
        )
        if resp.status_code == 200:
            data = resp.json()
            results = data.get("results", [])
            for r in results:
                r["shard_id"] = shard["shard_id"]
            return results
    except Exception as exc:
        pass
    return []


def _rrf_merge(shard_results: list[list[dict]], k: int = 60,
               top_k: int = 10) -> list[dict]:
    scores: dict[str, float] = {}
    meta: dict[str, dict] = {}

    for results in shard_results:
        for rank, doc in enumerate(results, start=1):
            doc_id = doc["doc_id"]
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)
            meta[doc_id] = doc

    merged = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    out = []
    for new_rank, (doc_id, rrf_score) in enumerate(merged[:top_k], start=1):
        d = {**meta[doc_id], "score": round(rrf_score, 6), "rank": new_rank}
        out.append(d)
    return out


def _score_merge(shard_results: list[list[dict]], top_k: int = 10) -> list[dict]:
    all_docs: dict[str, dict] = {}
    for results in shard_results:
        for doc in results:
            doc_id = doc["doc_id"]
            if doc_id not in all_docs or doc["score"] > all_docs[doc_id]["score"]:
                all_docs[doc_id] = doc

    merged = sorted(all_docs.values(), key=lambda x: x["score"], reverse=True)
    for i, d in enumerate(merged[:top_k]):
        d["rank"] = i + 1
    return merged[:top_k]


# ── Endpoints ────────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    return {"status": "ok", "service": "distributed_ir",
            "num_shards": len(_shards)}


@app.post("/shards/register")
def register_shard(cfg: ShardConfig):
    _shards[cfg.shard_id] = cfg.model_dump()
    return {"status": "registered", **cfg.model_dump()}


@app.get("/shards")
def list_shards():
    return {"shards": list(_shards.values()), "count": len(_shards)}


@app.delete("/shards/{shard_id}")
def delete_shard(shard_id: str):
    if shard_id not in _shards:
        raise HTTPException(404, f"Shard '{shard_id}' not found")
    _shards.pop(shard_id)
    return {"status": "removed", "shard_id": shard_id}


@app.post("/search")
async def distributed_search(req: DistributedSearchRequest):
    if not _shards:
        raise HTTPException(503, "No shards registered")

    async with httpx.AsyncClient() as client:
        req.query = await _preprocess(client, req.query)
        tasks = [_search_shard(client, shard, req)
                 for shard in _shards.values()]
        shard_results = await asyncio.gather(*tasks)

    # Filter empty shards
    non_empty = [r for r in shard_results if r]

    if not non_empty:
        return {"query": req.query, "results": [],
                "shards_queried": len(_shards), "fusion": req.fusion}

    if req.fusion == "rrf":
        merged = _rrf_merge(non_empty, k=req.rrf_k, top_k=req.top_k)
    else:
        merged = _score_merge(non_empty, top_k=req.top_k)

    return {
        "query": req.query,
        "dataset": req.dataset,
        "results": merged,
        "shards_queried": len(_shards),
        "shards_responded": len(non_empty),
        "fusion": req.fusion,
        "total": len(merged),
    }


@app.post("/search/shard/{shard_id}")
async def search_single_shard(shard_id: str, req: DistributedSearchRequest):
    if shard_id not in _shards:
        raise HTTPException(404, f"Shard '{shard_id}' not found")
    async with httpx.AsyncClient() as client:
        req.query = await _preprocess(client, req.query)
        results = await _search_shard(client, _shards[shard_id], req)
    return {"shard_id": shard_id, "results": results}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8012)
