from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import httpx
import os

router = APIRouter(prefix="/cluster", tags=["clustering"])

CLUSTERING_URL = os.getenv("CLUSTERING_URL", "http://localhost:8006")
INDEXING_URL   = os.getenv("INDEXING_URL",   "http://localhost:8002")


class ClusterSearchRequest(BaseModel):
    doc_ids:    list[str]
    dataset:    str
    n_clusters: int | None = None
    max_clusters: int = 6


@router.post("/results")
async def cluster_results(req: ClusterSearchRequest):
    """
    Cluster a list of doc_ids by fetching their texts from the document store,
    then calling the clustering service.
    """
    if len(req.doc_ids) < 2:
        raise HTTPException(status_code=400, detail="Need at least 2 documents")

    async with httpx.AsyncClient(timeout=30.0) as client:
        # Fetch raw texts from document store
        doc_resp = await client.post(
            f"{INDEXING_URL}/documents/batch",
            params={"dataset": req.dataset},
            json=req.doc_ids,
        )
        if doc_resp.status_code != 200:
            raise HTTPException(status_code=502, detail="Could not fetch document texts")

        docs = doc_resp.json()
        texts = [d.get("snippet") or d.get("title") or d["doc_id"] for d in docs]

        # Call clustering service
        cluster_resp = await client.post(
            f"{CLUSTERING_URL}/cluster",
            json={
                "doc_ids":     req.doc_ids,
                "texts":       texts,
                "n_clusters":  req.n_clusters,
                "max_clusters": req.max_clusters,
            },
        )
        if cluster_resp.status_code != 200:
            raise HTTPException(status_code=502, detail=cluster_resp.text)

    return cluster_resp.json()
