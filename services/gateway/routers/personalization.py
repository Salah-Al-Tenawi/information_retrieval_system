from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import httpx
import os

router = APIRouter(prefix="/personalization", tags=["personalization"])

PERSONALIZATION_URL = os.getenv("PERSONALIZATION_URL", "http://localhost:8009")


class RecordRequest(BaseModel):
    user_id: str
    query: str
    clicked_doc_id: str | None = None
    clicked_snippet: str | None = None


class ReRankRequest(BaseModel):
    user_id: str
    results: list[dict]
    top_k: int = 10


@router.post("/record")
async def record_interaction(req: RecordRequest):
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.post(f"{PERSONALIZATION_URL}/record", json=req.model_dump())
        if resp.status_code != 200:
            raise HTTPException(resp.status_code, resp.text)
        return resp.json()


@router.post("/rerank")
async def rerank(req: ReRankRequest):
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(f"{PERSONALIZATION_URL}/rerank", json=req.model_dump())
        if resp.status_code != 200:
            raise HTTPException(resp.status_code, resp.text)
        return resp.json()


@router.get("/profile/{user_id}")
async def get_profile(user_id: str):
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.get(f"{PERSONALIZATION_URL}/profile/{user_id}")
        if resp.status_code != 200:
            raise HTTPException(resp.status_code, resp.text)
        return resp.json()


@router.delete("/profile/{user_id}")
async def clear_profile(user_id: str):
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.delete(f"{PERSONALIZATION_URL}/profile/{user_id}")
        return resp.json()
