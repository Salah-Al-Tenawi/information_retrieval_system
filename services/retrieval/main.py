from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from enum import Enum
import pickle
import numpy as np
from pathlib import Path
import os
import faiss

from retrievers.vsm_tfidf import VSMRetriever
from retrievers.bm25_retriever import BM25Retriever
from retrievers.embedding.bert import BERTRetriever
from retrievers.hybrid.serial import HybridSerialRetriever
from retrievers.hybrid.parallel import HybridParallelRetriever

app = FastAPI(title="Retrieval Service", version="1.0.0")

INDEXES_DIR = Path(os.getenv("INDEXES_DIR", "./data/indexes"))
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

_retrievers: dict[str, dict] = {}


class ModelType(str, Enum):
    tfidf = "tfidf"
    bm25 = "bm25"
    bert = "bert"
    hybrid_serial = "hybrid_serial"
    hybrid_parallel = "hybrid_parallel"


class SearchRequest(BaseModel):
    query: str
    dataset: str
    model: ModelType = ModelType.tfidf
    top_k: int = 10
    bm25_k1: float = 1.5
    bm25_b: float = 0.75
    fusion: str = "rrf"


class SearchResponse(BaseModel):
    query: str
    model: str
    dataset: str
    results: list[dict]


@app.get("/health")
def health():
    return {"status": "ok", "service": "retrieval"}


@app.post("/load/{dataset}")
def load_dataset(dataset: str):
    base = INDEXES_DIR / dataset
    _retrievers[dataset] = {}

    with open(base / "tfidf.meta.pkl", "rb") as f:
        tfidf_data = pickle.load(f)
    from scipy.sparse import load_npz
    matrix = load_npz(str(base / "tfidf.matrix.npz"))
    _retrievers[dataset]["tfidf"] = VSMRetriever(tfidf_data["vectorizer"], matrix, tfidf_data["doc_ids"])

    with open(base / "bm25.pkl", "rb") as f:
        bm25_data = pickle.load(f)
    _retrievers[dataset]["bm25"] = BM25Retriever(
        bm25_data["tokenized_docs"], bm25_data["doc_ids"], bm25_data["k1"], bm25_data["b"]
    )

    faiss_index = faiss.read_index(str(base / "vector.faiss"))
    with open(base / "vector.meta.pkl", "rb") as f:
        vec_meta = pickle.load(f)
    _retrievers[dataset]["bert"] = BERTRetriever(EMBEDDING_MODEL, faiss_index, vec_meta["doc_ids"])

    vsm = _retrievers[dataset]["tfidf"]
    bert = _retrievers[dataset]["bert"]
    _retrievers[dataset]["hybrid_serial"] = HybridSerialRetriever(first=vsm, second=bert, candidate_k=100)
    _retrievers[dataset]["hybrid_parallel"] = HybridParallelRetriever(
        retrievers=[vsm, _retrievers[dataset]["bm25"], bert], fusion="rrf"
    )

    return {"status": "loaded", "dataset": dataset}


@app.post("/search", response_model=SearchResponse)
def search(req: SearchRequest):
    if req.dataset not in _retrievers:
        raise HTTPException(status_code=404, detail=f"Dataset '{req.dataset}' not loaded.")

    retriever = _retrievers[req.dataset].get(req.model.value)
    if retriever is None:
        raise HTTPException(status_code=400, detail=f"Model '{req.model}' not available.")

    if req.model == ModelType.bm25:
        results = retriever.retrieve(req.query, top_k=req.top_k, k1=req.bm25_k1, b=req.bm25_b)
    else:
        results = retriever.retrieve(req.query, top_k=req.top_k)

    return SearchResponse(
        query=req.query,
        model=req.model.value,
        dataset=req.dataset,
        results=[r.to_dict() for r in results],
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003)
