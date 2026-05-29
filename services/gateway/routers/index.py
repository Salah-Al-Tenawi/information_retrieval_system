from fastapi import APIRouter
from pydantic import BaseModel
import httpx
import os

router = APIRouter(prefix="/index", tags=["index"])

PREPROCESSING_URL = os.getenv("PREPROCESSING_URL", "http://localhost:8001")
INDEXING_URL = os.getenv("INDEXING_URL", "http://localhost:8002")
RETRIEVAL_URL = os.getenv("RETRIEVAL_URL", "http://localhost:8003")


class IndexDocumentRequest(BaseModel):
    dataset: str
    doc_id: str
    raw_text: str
    use_stemming: bool = True
    use_lemmatization: bool = False


@router.post("/document")
async def index_document(req: IndexDocumentRequest):
    async with httpx.AsyncClient(timeout=10.0) as client:
        preprocess_resp = await client.post(
            f"{PREPROCESSING_URL}/process",
            json={"text": req.raw_text, "use_stemming": req.use_stemming, "use_lemmatization": req.use_lemmatization},
        )
        processed_text = preprocess_resp.json()["processed"]

        add_resp = await client.post(
            f"{INDEXING_URL}/add",
            json={"dataset": req.dataset, "doc_id": req.doc_id, "text": processed_text},
        )
    return {"status": "indexed", "doc_id": req.doc_id, "dataset": req.dataset}


@router.post("/build/{dataset}")
async def build_indexes(dataset: str):
    async with httpx.AsyncClient(timeout=300.0) as client:
        await client.post(f"{INDEXING_URL}/build", json={"dataset": dataset})
        await client.post(f"{RETRIEVAL_URL}/load/{dataset}")
    return {"status": "built_and_loaded", "dataset": dataset}


@router.get("/stats/{dataset}")
async def get_stats(dataset: str):
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.get(f"{INDEXING_URL}/stats/{dataset}")
    return resp.json()
