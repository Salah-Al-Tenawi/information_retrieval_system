from fastapi import APIRouter
from pydantic import BaseModel
import httpx
import os

router = APIRouter(prefix="/evaluate", tags=["evaluate"])

RANKING_URL = os.getenv("RANKING_URL", "http://localhost:8004")


class EvaluateRequest(BaseModel):
    model: str
    dataset: str
    results_per_query: list[list[str]]
    qrels: list[list[str]]


@router.post("/")
async def evaluate(req: EvaluateRequest):
    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(f"{RANKING_URL}/evaluate", json=req.model_dump())
    return resp.json()


@router.post("/compare")
async def compare(evaluations: list[EvaluateRequest]):
    async with httpx.AsyncClient(timeout=120.0) as client:
        resp = await client.post(f"{RANKING_URL}/compare", json=[e.model_dump() for e in evaluations])
    return resp.json()
