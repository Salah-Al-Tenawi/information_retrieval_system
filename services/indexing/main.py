from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from pathlib import Path
import os

from indexes.inverted_index import InvertedIndex
from indexes.tfidf_index import TFIDFIndex
from indexes.bm25_index import BM25Index

app = FastAPI(title="Indexing Service", version="1.0.0")

INDEXES_DIR = Path(os.getenv("INDEXES_DIR", "./data/indexes"))

# In-memory registry: dataset -> index instances
_registry: dict[str, dict] = {}


def _get_or_create(dataset: str) -> dict:
    if dataset not in _registry:
        _registry[dataset] = {
            "inverted": InvertedIndex(),
            "tfidf": TFIDFIndex(),
            "bm25": BM25Index(),
        }
    return _registry[dataset]


class AddDocumentRequest(BaseModel):
    dataset: str
    doc_id: str
    text: str


class BuildRequest(BaseModel):
    dataset: str


class BM25RebuildRequest(BaseModel):
    dataset: str
    k1: float = 1.5
    b: float = 0.75


class IndexStatsResponse(BaseModel):
    dataset: str
    num_docs: int
    vocab_size: int


@app.get("/health")
def health():
    return {"status": "ok", "service": "indexing"}


@app.post("/add")
def add_document(req: AddDocumentRequest):
    indexes = _get_or_create(req.dataset)
    indexes["inverted"].add(req.doc_id, req.text)
    indexes["tfidf"].add(req.doc_id, req.text)
    indexes["bm25"].add(req.doc_id, req.text)
    return {"status": "added", "doc_id": req.doc_id}


@app.post("/build")
def build_indexes(req: BuildRequest):
    indexes = _get_or_create(req.dataset)
    indexes["tfidf"].build()
    indexes["bm25"].build()
    return {"status": "built", "dataset": req.dataset}


@app.post("/bm25/rebuild")
def rebuild_bm25(req: BM25RebuildRequest):
    indexes = _get_or_create(req.dataset)
    indexes["bm25"].rebuild(k1=req.k1, b=req.b)
    return {"status": "rebuilt", "k1": req.k1, "b": req.b}


@app.post("/save")
def save_indexes(dataset: str):
    indexes = _get_or_create(dataset)
    base = INDEXES_DIR / dataset
    indexes["inverted"].save(base / "inverted.pkl")
    indexes["tfidf"].save(base / "tfidf")
    indexes["bm25"].save(base / "bm25.pkl")
    return {"status": "saved", "dataset": dataset}


@app.post("/load")
def load_indexes(dataset: str):
    indexes = _get_or_create(dataset)
    base = INDEXES_DIR / dataset
    indexes["inverted"].load(base / "inverted.pkl")
    indexes["tfidf"].load(base / "tfidf")
    indexes["bm25"].load(base / "bm25.pkl")
    return {"status": "loaded", "dataset": dataset}


@app.get("/stats/{dataset}", response_model=IndexStatsResponse)
def get_stats(dataset: str):
    if dataset not in _registry:
        raise HTTPException(status_code=404, detail=f"Dataset '{dataset}' not indexed.")
    idx = _registry[dataset]
    return IndexStatsResponse(
        dataset=dataset,
        num_docs=idx["inverted"].size(),
        vocab_size=idx["inverted"].vocab_size(),
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)
