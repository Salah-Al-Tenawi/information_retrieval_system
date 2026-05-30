from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Literal
import httpx
import os

router = APIRouter(prefix="/agents", tags=["agents"])

AGENTS_URL = os.getenv("AGENTS_URL", "http://localhost:8014")


class AgentSearchRequest(BaseModel):
    query: str
    dataset: str
    strategy: Literal["auto", "focused", "exploratory", "comparison"] = "auto"
    model: str = "bm25"
    top_k: int = 10
    bm25_k1: float = 1.5
    bm25_b: float = 0.75


@router.post("/search")
async def agent_search(req: AgentSearchRequest):
    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(f"{AGENTS_URL}/agents/search", json=req.model_dump())
        if resp.status_code != 200:
            raise HTTPException(resp.status_code, resp.text)
        return resp.json()


@router.post("/plan")
async def agent_plan(req: AgentSearchRequest):
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(f"{AGENTS_URL}/agents/plan", json=req.model_dump())
        if resp.status_code != 200:
            raise HTTPException(resp.status_code, resp.text)
        return resp.json()


@router.get("/history")
async def agent_history(limit: int = 20):
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.get(f"{AGENTS_URL}/agents/history", params={"limit": limit})
        return resp.json()
