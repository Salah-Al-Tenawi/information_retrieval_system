from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import httpx
import os

router = APIRouter(prefix="/ltr", tags=["learning-to-rank"])

LTR_URL = os.getenv("LTR_URL", "http://localhost:8010")


class RankRequest(BaseModel):
    query: str
    dataset: str
    results: list[dict]


@router.post("/rank")
async def ltr_rank(req: RankRequest):
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(f"{LTR_URL}/rank", json=req.model_dump())
        if resp.status_code != 200:
            raise HTTPException(resp.status_code, resp.text)
        return resp.json()


@router.post("/train")
async def ltr_train(payload: dict):
    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(f"{LTR_URL}/train", json=payload)
        if resp.status_code != 200:
            raise HTTPException(resp.status_code, resp.text)
        return resp.json()


@router.get("/models")
async def list_models():
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.get(f"{LTR_URL}/models")
        return resp.json()
