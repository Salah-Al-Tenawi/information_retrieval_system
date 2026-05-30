from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import httpx
import os

router = APIRouter(prefix="/topics", tags=["topic-detection"])

TOPIC_DETECTION_URL = os.getenv("TOPIC_DETECTION_URL", "http://localhost:8008")


class TopicQueryRequest(BaseModel):
    text: str
    dataset: str
    top_topics: int = 3


@router.get("/{dataset}")
async def get_topics(dataset: str):
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(f"{TOPIC_DETECTION_URL}/topics/{dataset}")
        if resp.status_code != 200:
            raise HTTPException(resp.status_code, resp.text)
        return resp.json()


@router.post("/detect")
async def detect_topics(req: TopicQueryRequest):
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(f"{TOPIC_DETECTION_URL}/detect", json=req.model_dump())
        if resp.status_code != 200:
            raise HTTPException(resp.status_code, resp.text)
        return resp.json()


@router.post("/load/{dataset}")
async def load_model(dataset: str):
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(f"{TOPIC_DETECTION_URL}/load/{dataset}")
        if resp.status_code != 200:
            raise HTTPException(resp.status_code, resp.text)
        return resp.json()
