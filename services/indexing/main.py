from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from pathlib import Path
import os

from indexes.inverted_index import InvertedIndex
from indexes.tfidf_index import TFIDFIndex
from indexes.bm25_index import BM25Index
from indexes.document_store import DocumentStore

app = FastAPI(title="Indexing Service", version="1.0.0")

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
INDEXES_DIR = Path(os.getenv("INDEXES_DIR", str(_PROJECT_ROOT / "data" / "indexes")))

_registry: dict[str, dict] = {}


def _get_or_create(dataset: str) -> dict:
    if dataset not in _registry:
        _registry[dataset] = {
            "inverted": InvertedIndex(),
            "tfidf":    TFIDFIndex(),
            "bm25":     BM25Index(),
            "store":    DocumentStore(),
        }
    return _registry[dataset]


def _ensure_loaded(dataset: str) -> bool:
    """Lazy-load a dataset's document store from disk if not already in memory.
    Lets snippet/document lookups (used by RAG and search) work without an
    explicit /load call after a fresh service start. Returns True if available."""
    if dataset in _registry and _registry[dataset]["store"].size() > 0:
        return True
    store_path = INDEXES_DIR / dataset / "store.pkl"
    if not store_path.exists():
        return False
    idx = _get_or_create(dataset)
    idx["store"].load(store_path)
    return idx["store"].size() > 0


def _save_all(dataset: str) -> None:
    indexes = _registry[dataset]
    base = INDEXES_DIR / dataset
    base.mkdir(parents=True, exist_ok=True)
    indexes["inverted"].save(base / "inverted.pkl")
    indexes["tfidf"].save(base / "tfidf")
    indexes["bm25"].save(base / "bm25.pkl")
    indexes["store"].save(base / "store.pkl")


class AddDocumentRequest(BaseModel):
    dataset: str
    doc_id: str
    text: str          # preprocessed text for indexing
    raw_text: str = "" # original text for display
    title: str = ""


class BulkAddRequest(BaseModel):
    dataset: str
    docs: list[dict]   # each: {doc_id, text, raw_text, title}


class BuildRequest(BaseModel):
    dataset: str


class BM25RebuildRequest(BaseModel):
    dataset: str
    k1: float = 1.5
    b: float = 0.75


class SaveLoadRequest(BaseModel):
    dataset: str


class IndexStatsResponse(BaseModel):
    dataset: str
    num_docs: int
    vocab_size: int


class DocumentResponse(BaseModel):
    doc_id: str
    title: str
    snippet: str


@app.get("/health")
def health():
    return {"status": "ok", "service": "indexing"}


@app.post("/add")
def add_document(req: AddDocumentRequest):
    indexes = _get_or_create(req.dataset)
    indexes["inverted"].add(req.doc_id, req.text)
    indexes["tfidf"].add(req.doc_id, req.text)
    indexes["bm25"].add(req.doc_id, req.text)
    indexes["store"].add(req.doc_id, req.raw_text or req.text, req.title)
    return {"status": "added", "doc_id": req.doc_id}


@app.post("/add/batch")
def add_batch(req: BulkAddRequest):
    indexes = _get_or_create(req.dataset)
    for doc in req.docs:
        doc_id   = doc["doc_id"]
        text     = doc["text"]
        raw_text = doc.get("raw_text", text)
        title    = doc.get("title", "")
        indexes["inverted"].add(doc_id, text)
        indexes["tfidf"].add(doc_id, text)
        indexes["bm25"].add(doc_id, text)
        indexes["store"].add(doc_id, raw_text, title)
    return {"status": "added", "count": len(req.docs)}


@app.post("/build")
def build_indexes(req: BuildRequest):
    indexes = _get_or_create(req.dataset)
    indexes["tfidf"].build()
    indexes["bm25"].build()
    _save_all(req.dataset)
    return {"status": "built_and_saved", "dataset": req.dataset, "num_docs": indexes["inverted"].size()}


@app.post("/bm25/rebuild")
def rebuild_bm25(req: BM25RebuildRequest):
    indexes = _get_or_create(req.dataset)
    indexes["bm25"].rebuild(k1=req.k1, b=req.b)
    return {"status": "rebuilt", "k1": req.k1, "b": req.b}


@app.post("/save")
def save_indexes(req: SaveLoadRequest):
    if req.dataset not in _registry:
        raise HTTPException(status_code=404, detail=f"Dataset '{req.dataset}' not in memory.")
    _save_all(req.dataset)
    return {"status": "saved", "dataset": req.dataset}


@app.post("/load")
def load_indexes(req: SaveLoadRequest):
    indexes = _get_or_create(req.dataset)
    base = INDEXES_DIR / req.dataset
    if not base.exists():
        raise HTTPException(status_code=404, detail=f"No saved indexes for '{req.dataset}'.")
    indexes["inverted"].load(base / "inverted.pkl")
    indexes["tfidf"].load(base / "tfidf")
    indexes["bm25"].load(base / "bm25.pkl")
    if (base / "store.pkl").exists():
        indexes["store"].load(base / "store.pkl")
    return {"status": "loaded", "dataset": req.dataset, "num_docs": indexes["inverted"].size()}


@app.get("/document/{dataset}/{doc_id}", response_model=DocumentResponse)
def get_document(dataset: str, doc_id: str):
    if not _ensure_loaded(dataset):
        raise HTTPException(status_code=404, detail=f"Dataset '{dataset}' not loaded.")
    store: DocumentStore = _registry[dataset]["store"]
    return DocumentResponse(
        doc_id=doc_id,
        title=store.title(doc_id),
        snippet=store.snippet(doc_id, max_chars=300),
    )


@app.post("/documents/batch")
def get_documents_batch(dataset: str, doc_ids: list[str]):
    if not _ensure_loaded(dataset):
        raise HTTPException(status_code=404, detail=f"Dataset '{dataset}' not loaded.")
    store: DocumentStore = _registry[dataset]["store"]
    return [
        {"doc_id": d, "title": store.title(d), "snippet": store.snippet(d, 200)}
        for d in doc_ids
    ]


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
