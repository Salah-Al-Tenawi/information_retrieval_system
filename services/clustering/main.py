from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from clusterer import DocumentClusterer

app = FastAPI(title="Clustering Service", version="1.0.0")
_clusterer = DocumentClusterer()


class ClusterRequest(BaseModel):
    doc_ids: list[str]
    texts: list[str]           # raw (unprocessed) texts for meaningful labeling
    n_clusters: int | None = None
    max_clusters: int = 6


class ClusterResponse(BaseModel):
    num_clusters: int
    clusters: list[dict]


@app.get("/health")
def health():
    return {"status": "ok", "service": "clustering"}


@app.post("/cluster", response_model=ClusterResponse)
def cluster(req: ClusterRequest):
    if len(req.doc_ids) != len(req.texts):
        raise HTTPException(status_code=400, detail="doc_ids and texts must have same length")
    if len(req.doc_ids) < 2:
        raise HTTPException(status_code=400, detail="Need at least 2 documents to cluster")

    clusters = _clusterer.cluster_results(
        doc_ids=req.doc_ids,
        texts=req.texts,
        n_clusters=req.n_clusters,
        max_clusters=req.max_clusters,
    )
    return ClusterResponse(
        num_clusters=len(clusters),
        clusters=[c.to_dict() for c in clusters],
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8006)
