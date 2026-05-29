from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import httpx
import os

router = APIRouter(prefix="/search", tags=["search"])

RETRIEVAL_URL = os.getenv("RETRIEVAL_URL", "http://localhost:8003")
QUERY_REFINEMENT_URL = os.getenv("QUERY_REFINEMENT_URL", "http://localhost:8005")


class SearchRequest(BaseModel):
    query: str
    dataset: str
    model: str = "tfidf"
    top_k: int = 10
    bm25_k1: float = 1.5
    bm25_b: float = 0.75
    use_query_refinement: bool = False
    correct_spelling: bool = True
    expand_synonyms: bool = False


@router.post("/")
async def search(req: SearchRequest):
    query = req.query

    if req.use_query_refinement:
        async with httpx.AsyncClient(timeout=10.0) as client:
            refine_resp = await client.post(
                f"{QUERY_REFINEMENT_URL}/refine",
                json={"query": query, "correct_spelling": req.correct_spelling, "expand_synonyms": req.expand_synonyms},
            )
            if refine_resp.status_code == 200:
                query = refine_resp.json()["refined"]

    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            f"{RETRIEVAL_URL}/search",
            json={
                "query": query,
                "dataset": req.dataset,
                "model": req.model,
                "top_k": req.top_k,
                "bm25_k1": req.bm25_k1,
                "bm25_b": req.bm25_b,
            },
        )

    if resp.status_code != 200:
        raise HTTPException(status_code=resp.status_code, detail=resp.text)

    result = resp.json()
    result["refined_query"] = query if query != req.query else None
    return result


@router.get("/suggest")
async def suggest(prefix: str, top_k: int = 5):
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.post(f"{QUERY_REFINEMENT_URL}/suggest", json={"prefix": prefix, "top_k": top_k})
    return resp.json()
