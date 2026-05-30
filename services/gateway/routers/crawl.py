from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import httpx
import os

router = APIRouter(prefix="/crawl", tags=["crawling"])

CRAWLING_URL = os.getenv("CRAWLING_URL", "http://localhost:8011")


class CrawlRequest(BaseModel):
    seed_url: str
    max_pages: int = 20
    max_depth: int = 2
    same_domain: bool = True
    dataset_name: str = "crawled"


@router.post("/start")
async def start_crawl(req: CrawlRequest):
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(f"{CRAWLING_URL}/crawl/start", json=req.model_dump())
        if resp.status_code != 200:
            raise HTTPException(resp.status_code, resp.text)
        return resp.json()


@router.get("/status/{job_id}")
async def get_status(job_id: str):
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.get(f"{CRAWLING_URL}/crawl/status/{job_id}")
        if resp.status_code != 200:
            raise HTTPException(resp.status_code, resp.text)
        return resp.json()


@router.get("/results/{job_id}")
async def get_results(job_id: str, limit: int = 50):
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.get(f"{CRAWLING_URL}/crawl/results/{job_id}",
                                params={"limit": limit})
        if resp.status_code != 200:
            raise HTTPException(resp.status_code, resp.text)
        return resp.json()


@router.post("/index/{job_id}")
async def index_crawled(job_id: str):
    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(f"{CRAWLING_URL}/crawl/index/{job_id}")
        if resp.status_code != 200:
            raise HTTPException(resp.status_code, resp.text)
        return resp.json()


@router.get("/jobs")
async def list_jobs():
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.get(f"{CRAWLING_URL}/crawl/jobs")
        return resp.json()
