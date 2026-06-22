from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import httpx
import os

router = APIRouter(prefix="/rag", tags=["rag"])

RAG_URL = os.getenv("RAG_URL", "http://localhost:8013")


class RAGRequest(BaseModel):
    query: str
    dataset: str
    model: str = "bm25"
    top_k: int = 5
    bm25_k1: float = 1.5
    bm25_b: float = 0.75


@router.post("/query")
async def rag_query(req: RAGRequest):
    # First call loads flan-t5 lazily (cold start can take >60s); allow ample
    # time so the gateway doesn't return 500 before the model finishes loading.
    async with httpx.AsyncClient(timeout=180.0) as client:
        resp = await client.post(f"{RAG_URL}/rag/query", json=req.model_dump())
        if resp.status_code != 200:
            raise HTTPException(resp.status_code, resp.text)
        return resp.json()


@router.post("/context")
async def rag_context(req: RAGRequest):
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(f"{RAG_URL}/rag/context", json=req.model_dump())
        if resp.status_code != 200:
            raise HTTPException(resp.status_code, resp.text)
        return resp.json()


@router.get("/status")
async def rag_status():
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.get(f"{RAG_URL}/rag/status")
        return resp.json()
