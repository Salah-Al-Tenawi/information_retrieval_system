from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import httpx
import os

router = APIRouter(prefix="/search", tags=["search"])

PREPROCESSING_URL   = os.getenv("PREPROCESSING_URL",    "http://localhost:8001")
RETRIEVAL_URL       = os.getenv("RETRIEVAL_URL",         "http://localhost:8003")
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
    # preprocessing options — must match how documents were indexed
    use_stemming: bool = True
    use_lemmatization: bool = False


async def _preprocess(client: httpx.AsyncClient, text: str, use_stemming: bool, use_lemmatization: bool) -> str:
    """Send query through the same preprocessing pipeline used for documents."""
    try:
        resp = await client.post(
            f"{PREPROCESSING_URL}/process",
            json={"text": text, "use_stemming": use_stemming, "use_lemmatization": use_lemmatization},
            timeout=10.0,
        )
        if resp.status_code == 200:
            return resp.json()["processed"]
    except Exception:
        pass
    return text  # fallback: return raw query


@router.post("/")
async def search(req: SearchRequest):
    query = req.query
    original_query = req.query

    async with httpx.AsyncClient(timeout=30.0) as client:
        # Step 1: optional query refinement (spelling, expansion)
        if req.use_query_refinement:
            try:
                refine_resp = await client.post(
                    f"{QUERY_REFINEMENT_URL}/refine",
                    json={
                        "query": query,
                        "correct_spelling": req.correct_spelling,
                        "expand_synonyms": req.expand_synonyms,
                        "record_history": True,
                    },
                    timeout=10.0,
                )
                if refine_resp.status_code == 200:
                    query = refine_resp.json()["refined"]
            except Exception:
                pass

        # Step 2: preprocess query with SAME pipeline as documents
        processed_query = await _preprocess(client, query, req.use_stemming, req.use_lemmatization)

        # Step 3: retrieve
        resp = await client.post(
            f"{RETRIEVAL_URL}/search",
            json={
                "query": processed_query,
                "dataset": req.dataset,
                "model": req.model,
                "top_k": req.top_k,
                "bm25_k1": req.bm25_k1,
                "bm25_b": req.bm25_b,
            },
            timeout=30.0,
        )

    if resp.status_code != 200:
        raise HTTPException(status_code=resp.status_code, detail=resp.text)

    result = resp.json()
    result["original_query"]  = original_query
    result["processed_query"] = processed_query
    result["refined_query"]   = query if query != original_query else None
    return result


@router.get("/suggest")
async def suggest(prefix: str, top_k: int = 5):
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.post(
            f"{QUERY_REFINEMENT_URL}/suggest",
            json={"prefix": prefix, "top_k": top_k},
        )
    return resp.json()
