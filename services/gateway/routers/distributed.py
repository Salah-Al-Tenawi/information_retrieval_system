from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Literal
import httpx
import os

router = APIRouter(prefix="/distributed", tags=["distributed-ir"])

DISTRIBUTED_IR_URL = os.getenv("DISTRIBUTED_IR_URL", "http://localhost:8012")


class DistributedSearchRequest(BaseModel):
    query: str
    dataset: str
    model: str = "bm25"
    top_k: int = 10
    bm25_k1: float = 1.5
    bm25_b: float = 0.75
    fusion: Literal["rrf", "score"] = "rrf"


class ShardConfig(BaseModel):
    shard_id: str
    name: str = ""
    retrieval_url: str
    dataset: str | None = None


@router.post("/search")
async def distributed_search(req: DistributedSearchRequest):
    async with httpx.AsyncClient(timeout=45.0) as client:
        resp = await client.post(f"{DISTRIBUTED_IR_URL}/search", json=req.model_dump())
        if resp.status_code != 200:
            raise HTTPException(resp.status_code, resp.text)
        return resp.json()


@router.get("/shards")
async def list_shards():
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.get(f"{DISTRIBUTED_IR_URL}/shards")
        return resp.json()


@router.post("/shards/register")
async def register_shard(cfg: ShardConfig):
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.post(f"{DISTRIBUTED_IR_URL}/shards/register",
                                 json=cfg.model_dump())
        if resp.status_code != 200:
            raise HTTPException(resp.status_code, resp.text)
        return resp.json()
