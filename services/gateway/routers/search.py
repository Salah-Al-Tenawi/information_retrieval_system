from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import httpx
import os

router = APIRouter(prefix="/search", tags=["search"])

PREPROCESSING_URL    = os.getenv("PREPROCESSING_URL",    "http://localhost:8001")
RETRIEVAL_URL        = os.getenv("RETRIEVAL_URL",         "http://localhost:8003")
QUERY_REFINEMENT_URL = os.getenv("QUERY_REFINEMENT_URL", "http://localhost:8005")
INDEXING_URL         = os.getenv("INDEXING_URL",          "http://localhost:8002")


class SearchRequest(BaseModel):
    query: str
    dataset: str
    model: str = "tfidf"
    top_k: int = 10
    bm25_k1: float = 1.5
    bm25_b: float = 0.75
    fusion: str = "rrf"                          # hybrid_parallel: "rrf" | "linear"
    fusion_weights: list[float] | None = None    # linear weights: [tfidf, bm25, bert, word2vec]
    use_query_refinement: bool = False
    correct_spelling: bool = True
    expand_synonyms: bool = False
    use_stemming: bool = True
    use_lemmatization: bool = False


async def _preprocess(client: httpx.AsyncClient, text: str,
                      use_stemming: bool, use_lemmatization: bool) -> str:
    try:
        resp = await client.post(
            f"{PREPROCESSING_URL}/process",
            json={"text": text, "use_stemming": use_stemming,
                  "use_lemmatization": use_lemmatization},
            timeout=10.0,
        )
        if resp.status_code == 200:
            return resp.json()["processed"]
    except Exception:
        pass
    return text


async def _enrich_results(client: httpx.AsyncClient,
                          dataset: str, results: list[dict]) -> list[dict]:
    """Fetch title + snippet + full original content for each result from the
    indexing document store (full content is shown inline on the UI)."""
    if not results:
        return results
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
                r["title"]   = info.get("title", r["doc_id"])
                r["snippet"] = info.get("snippet", "")
                r["content"] = info.get("content", "")
    except Exception:
        pass
    return results


@router.post("/")
async def search(req: SearchRequest):
    query = req.query
    original_query = req.query

    async with httpx.AsyncClient(timeout=30.0) as client:
        # Step 1 — optional query refinement
        if req.use_query_refinement:
            try:
                refine_resp = await client.post(
                    f"{QUERY_REFINEMENT_URL}/refine",
                    json={
                        "query": query,
                        "correct_spelling": req.correct_spelling,
                        "expand_synonyms":  req.expand_synonyms,
                        "record_history":   True,
                    },
                    timeout=10.0,
                )
                if refine_resp.status_code == 200:
                    query = refine_resp.json()["refined"]
            except Exception:
                pass

        # Step 2 — preprocess query with same pipeline as documents
        processed_query = await _preprocess(
            client, query, req.use_stemming, req.use_lemmatization
        )

        # Step 3 — retrieve
        resp = await client.post(
            f"{RETRIEVAL_URL}/search",
            json={
                "query":    processed_query,
                "dataset":  req.dataset,
                "model":    req.model,
                "top_k":    req.top_k,
                "bm25_k1":  req.bm25_k1,
                "bm25_b":   req.bm25_b,
                "fusion":   req.fusion,
                "fusion_weights": req.fusion_weights,
            },
            timeout=30.0,
        )
        if resp.status_code != 200:
            raise HTTPException(status_code=resp.status_code, detail=resp.text)

        data = resp.json()

        # Step 4 — enrich results with title + snippet from document store
        data["results"] = await _enrich_results(client, req.dataset, data["results"])

    data["original_query"]  = original_query
    data["processed_query"] = processed_query
    data["refined_query"]   = query if query != original_query else None
    return data


@router.get("/suggest")
async def suggest(prefix: str, top_k: int = 5):
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.post(
            f"{QUERY_REFINEMENT_URL}/suggest",
            json={"prefix": prefix, "top_k": top_k},
        )
    return resp.json()
