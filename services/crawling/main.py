"""
Web Crawling Service :8011

Async BFS web crawler.  Crawls a seed URL up to max_pages and optionally
pushes discovered documents to the Indexing service.

Endpoints:
  POST /crawl/start  — launch a crawl job (returns job_id immediately)
  GET  /crawl/status/{job_id}
  GET  /crawl/results/{job_id}
  POST /crawl/index/{job_id} — forward crawled docs to Indexing service
  DELETE /crawl/{job_id}
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Literal
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup
from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, HttpUrl

app = FastAPI(title="Web Crawling Service", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

INDEXING_URL = os.getenv("INDEXING_URL", "http://localhost:8002")

# Persist crawled data to disk so it can be submitted even if never indexed.
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
CRAWL_DIR = Path(os.getenv("CRAWL_OUTPUT_DIR", str(_PROJECT_ROOT / "data" / "crawl_output")))
CRAWL_DIR.mkdir(parents=True, exist_ok=True)

# job_id -> job state
_jobs: dict[str, dict] = {}


def _persist_crawl(job_id: str, docs: list[dict], meta: dict) -> str:
    """Write crawled docs + run metadata to disk. Returns the file path."""
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = CRAWL_DIR / f"crawl_{job_id}_{ts}.json"
    payload = {
        "job_id": job_id,
        "seed_url": meta.get("seed_url"),
        "dataset_name": meta.get("dataset_name"),
        "crawled_at": datetime.now().isoformat(),
        "num_docs": len(docs),
        "documents": docs,
    }
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return str(out_path)


# ── Pydantic models ──────────────────────────────────────────────────────────

class CrawlRequest(BaseModel):
    seed_url: str
    max_pages: int = 20
    max_depth: int = 2
    same_domain: bool = True
    dataset_name: str = "crawled"


# ── Crawler logic ────────────────────────────────────────────────────────────

def _extract_text(html: str) -> tuple[str, str]:
    """Return (title, body_text) stripped of tags."""
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.string.strip() if soup.title and soup.title.string else ""
    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()
    text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))
    return title, text[:2000]   # cap snippet at 2 KB


def _same_domain(base: str, url: str) -> bool:
    return urlparse(url).netloc == urlparse(base).netloc


async def _crawl(job_id: str, seed: str, max_pages: int,
                 max_depth: int, same_domain: bool) -> None:
    job = _jobs[job_id]
    job["status"] = "running"
    job["started_at"] = datetime.now().isoformat()

    visited: set[str] = set()
    queue: list[tuple[str, int]] = [(seed, 0)]   # (url, depth)
    docs: list[dict] = []

    # Full browser-like headers — many sites (e.g. Wikipedia) return 403
    # to requests that send only a bare User-Agent.
    # Note: do NOT set Accept-Encoding manually — httpx advertises only the
    # encodings it can actually decode. Forcing "br" without brotli installed
    # yields undecodable bodies and zero discovered links.
    headers = {
        "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                       "AppleWebKit/537.36 (KHTML, like Gecko) "
                       "Chrome/120.0 Safari/537.36 IR-Crawler/1.0 (university project)"),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }

    async with httpx.AsyncClient(headers=headers, timeout=10.0,
                                  follow_redirects=True) as client:
        while queue and len(visited) < max_pages:
            url, depth = queue.pop(0)
            if url in visited:
                continue
            visited.add(url)

            try:
                resp = await client.get(url)
                if resp.status_code != 200:
                    continue
                ct = resp.headers.get("content-type", "")
                if "text/html" not in ct:
                    continue

                title, text = _extract_text(resp.text)
                docs.append({
                    "doc_id": f"crawl_{job_id}_{len(docs)}",
                    "url": url,
                    "title": title,
                    "text": text,
                    "crawled_at": datetime.now().isoformat(),
                })
                job["crawled"] = len(docs)

                # Discover links
                if depth < max_depth:
                    soup = BeautifulSoup(resp.text, "html.parser")
                    for a in soup.find_all("a", href=True):
                        href = urljoin(url, a["href"])
                        parsed = urlparse(href)
                        if parsed.scheme not in ("http", "https"):
                            continue
                        href = parsed._replace(fragment="").geturl()
                        if href not in visited:
                            if not same_domain or _same_domain(seed, href):
                                queue.append((href, depth + 1))

            except Exception as exc:
                job.setdefault("errors", []).append({"url": url, "error": str(exc)})

    job["status"] = "done"
    job["finished_at"] = datetime.now().isoformat()
    job["docs"] = docs
    job["total"] = len(docs)

    # Always persist to disk — required for submission regardless of indexing.
    if docs:
        try:
            job["saved_file"] = _persist_crawl(job_id, docs, job)
        except Exception as exc:
            job.setdefault("errors", []).append({"url": "<save>", "error": str(exc)})


# ── Endpoints ────────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    return {"status": "ok", "service": "crawling"}


@app.post("/crawl/start")
async def start_crawl(req: CrawlRequest, background_tasks: BackgroundTasks):
    job_id = str(uuid.uuid4())[:8]
    _jobs[job_id] = {
        "job_id": job_id,
        "seed_url": req.seed_url,
        "dataset_name": req.dataset_name,
        "max_pages": req.max_pages,
        "status": "queued",
        "crawled": 0,
        "total": 0,
        "docs": [],
    }
    background_tasks.add_task(
        _crawl, job_id, req.seed_url,
        req.max_pages, req.max_depth, req.same_domain,
    )
    return {"job_id": job_id, "status": "queued", "seed_url": req.seed_url}


@app.get("/crawl/status/{job_id}")
def get_status(job_id: str):
    if job_id not in _jobs:
        raise HTTPException(404, f"Job '{job_id}' not found")
    j = _jobs[job_id]
    return {
        "job_id": job_id,
        "status": j["status"],
        "crawled": j["crawled"],
        "total": j.get("total", 0),
        "errors": len(j.get("errors", [])),
        "saved_file": j.get("saved_file"),
    }


@app.get("/crawl/results/{job_id}")
def get_results(job_id: str, limit: int = 50):
    if job_id not in _jobs:
        raise HTTPException(404, f"Job '{job_id}' not found")
    j = _jobs[job_id]
    return {
        "job_id": job_id,
        "status": j["status"],
        "docs": j["docs"][:limit],
        "total": j.get("total", 0),
        "saved_file": j.get("saved_file"),
    }


@app.post("/crawl/index/{job_id}")
async def index_crawled(job_id: str):
    if job_id not in _jobs:
        raise HTTPException(404, f"Job '{job_id}' not found")
    j = _jobs[job_id]
    if j["status"] != "done":
        raise HTTPException(400, "Crawl job not finished yet")
    if not j["docs"]:
        raise HTTPException(400, "No documents to index")

    dataset = j["dataset_name"]
    payload = {
        "dataset": dataset,
        "documents": [
            {"doc_id": d["doc_id"], "text": d["text"], "title": d["title"]}
            for d in j["docs"]
        ],
    }

    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(f"{INDEXING_URL}/index/bulk", json=payload)
        if resp.status_code != 200:
            raise HTTPException(502, f"Indexing service error: {resp.text}")

    return {"status": "indexed", "dataset": dataset, "num_docs": len(j["docs"])}


@app.delete("/crawl/{job_id}")
def delete_job(job_id: str):
    _jobs.pop(job_id, None)
    return {"status": "deleted", "job_id": job_id}


@app.get("/crawl/jobs")
def list_jobs():
    return [
        {"job_id": j["job_id"], "status": j["status"],
         "seed_url": j["seed_url"], "crawled": j["crawled"],
         "saved_file": j.get("saved_file")}
        for j in _jobs.values()
    ]


@app.get("/crawl/files")
def list_saved_files():
    """List all crawl data files persisted to disk (for submission)."""
    files = sorted(CRAWL_DIR.glob("crawl_*.json"))
    return {
        "output_dir": str(CRAWL_DIR),
        "count": len(files),
        "files": [
            {"name": f.name, "path": str(f), "size_kb": round(f.stat().st_size / 1024, 1)}
            for f in files
        ],
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8011)
