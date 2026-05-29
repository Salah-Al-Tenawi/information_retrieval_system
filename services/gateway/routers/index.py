from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import httpx
import os

router = APIRouter(prefix="/index", tags=["index"])

PREPROCESSING_URL    = os.getenv("PREPROCESSING_URL",  "http://localhost:8001")
INDEXING_URL         = os.getenv("INDEXING_URL",        "http://localhost:8002")
RETRIEVAL_URL        = os.getenv("RETRIEVAL_URL",       "http://localhost:8003")


class IndexDocumentRequest(BaseModel):
    dataset: str
    doc_id: str
    raw_text: str
    title: str = ""
    use_stemming: bool = True
    use_lemmatization: bool = False


@router.post("/document")
async def index_document(req: IndexDocumentRequest):
    async with httpx.AsyncClient(timeout=10.0) as client:
        # 1. Preprocess text for indexing
        preprocess_resp = await client.post(
            f"{PREPROCESSING_URL}/process",
            json={
                "text": req.raw_text,
                "use_stemming": req.use_stemming,
                "use_lemmatization": req.use_lemmatization,
            },
        )
        if preprocess_resp.status_code != 200:
            raise HTTPException(status_code=502, detail="Preprocessing service error")
        processed_text = preprocess_resp.json()["processed"]

        # 2. Add to index — pass both processed text AND raw_text for display
        await client.post(
            f"{INDEXING_URL}/add",
            json={
                "dataset":  req.dataset,
                "doc_id":   req.doc_id,
                "text":     processed_text,   # used for matching
                "raw_text": req.raw_text,      # stored for display
                "title":    req.title,
            },
        )
    return {"status": "indexed", "doc_id": req.doc_id, "dataset": req.dataset}


@router.post("/build/{dataset}")
async def build_indexes(dataset: str):
    async with httpx.AsyncClient(timeout=600.0) as client:
        build_resp = await client.post(
            f"{INDEXING_URL}/build", json={"dataset": dataset}
        )
        if build_resp.status_code != 200:
            raise HTTPException(status_code=502, detail=f"Build failed: {build_resp.text}")
        build_data = build_resp.json()

        load_resp = await client.post(f"{RETRIEVAL_URL}/load/{dataset}")
        if load_resp.status_code != 200:
            raise HTTPException(status_code=502, detail=f"Retrieval load failed: {load_resp.text}")
        load_data = load_resp.json()

    return {
        "status":         "ready",
        "dataset":        dataset,
        "num_docs":       build_data.get("num_docs"),
        "loaded_models":  load_data.get("loaded_models", []),
        "skipped_models": load_data.get("skipped_models", []),
    }


@router.get("/stats/{dataset}")
async def get_stats(dataset: str):
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.get(f"{INDEXING_URL}/stats/{dataset}")
    if resp.status_code == 404:
        raise HTTPException(status_code=404, detail=f"Dataset '{dataset}' not indexed.")
    return resp.json()


@router.get("/available/{dataset}")
async def get_available_models(dataset: str):
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.get(f"{RETRIEVAL_URL}/available/{dataset}")
    return resp.json()
