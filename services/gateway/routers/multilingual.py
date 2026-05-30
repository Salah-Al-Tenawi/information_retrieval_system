from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import httpx
import os

router = APIRouter(prefix="/multilingual", tags=["multilingual"])

MULTILINGUAL_URL = os.getenv("MULTILINGUAL_URL", "http://localhost:8007")


class MultilingualSearchRequest(BaseModel):
    query: str
    dataset: str
    top_k: int = 10


@router.post("/search")
async def multilingual_search(req: MultilingualSearchRequest):
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(f"{MULTILINGUAL_URL}/search", json=req.model_dump())
        if resp.status_code != 200:
            raise HTTPException(resp.status_code, resp.text)
        return resp.json()


@router.get("/languages")
async def supported_languages():
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.get(f"{MULTILINGUAL_URL}/languages")
        return resp.json()


@router.post("/load/{dataset}")
async def load_index(dataset: str):
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(f"{MULTILINGUAL_URL}/load/{dataset}")
        if resp.status_code != 200:
            raise HTTPException(resp.status_code, resp.text)
        return resp.json()
