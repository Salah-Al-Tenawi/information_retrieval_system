from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from pathlib import Path
import logging
import os

from indexes.inverted_index import InvertedIndex
from indexes.tfidf_index import TFIDFIndex
from indexes.bm25_index import BM25Index
from indexes.document_store import DocumentStore

logger = logging.getLogger("indexing")
app = FastAPI(title="Indexing Service", version="1.0.0")

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
INDEXES_DIR = Path(os.getenv("INDEXES_DIR", str(_PROJECT_ROOT / "data" / "indexes")))

# Where the ORIGINAL document text is stored for read-by-ID at display time.
# "mongo" persists docs in MongoDB (read back by _id); "pickle" keeps the
# legacy in-memory + store.pkl store. Mongo falls back to pickle if unreachable.
DOC_STORE_BACKEND = os.getenv("DOC_STORE_BACKEND", "mongo").lower()

_registry: dict[str, dict] = {}


def _make_store(dataset: str):
    """Build the document store for a dataset honouring DOC_STORE_BACKEND,
    falling back to the pickle store if MongoDB is configured but unreachable."""
    if DOC_STORE_BACKEND == "mongo":
        try:
            from indexes.mongo_document_store import MongoDocumentStore
            return MongoDocumentStore(dataset)
        except Exception as e:
            logger.warning(f"[{dataset}] MongoDB unavailable ({e}); using pickle store")
    return DocumentStore()


def _get_or_create(dataset: str) -> dict:
    if dataset not in _registry:
        _registry[dataset] = {
            "inverted": InvertedIndex(),
            "tfidf":    TFIDFIndex(),
            "bm25":     BM25Index(),
            "store":    _make_store(dataset),
        }
    return _registry[dataset]


def _ensure_loaded(dataset: str) -> bool:
    """Make a dataset's document store usable for read-by-ID lookups (used by
    search enrichment, RAG and agents) without an explicit /load call.

    For the Mongo backend the data already lives in the database, so a non-empty
    collection means "loaded". For the pickle backend we lazy-load store.pkl.
    Returns True if documents are available."""
    idx = _get_or_create(dataset)
    if idx["store"].size() > 0:
        return True
    # Pickle backend (or Mongo fallback): hydrate from disk if present.
    store_path = INDEXES_DIR / dataset / "store.pkl"
    if store_path.exists():
        idx["store"].load(store_path)        # no-op for the Mongo store
        return idx["store"].size() > 0
    return False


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
    store_docs = []
    for doc in req.docs:
        doc_id   = doc["doc_id"]
        text     = doc["text"]
        raw_text = doc.get("raw_text", text)
        title    = doc.get("title", "")
        indexes["inverted"].add(doc_id, text)
        indexes["tfidf"].add(doc_id, text)
        indexes["bm25"].add(doc_id, text)
        store_docs.append({"doc_id": doc_id, "text": raw_text, "title": title})
    indexes["store"].add_many(store_docs)   # bulk write (one DB round-trip for Mongo)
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
    store = _registry[dataset]["store"]
    return DocumentResponse(
        doc_id=doc_id,
        title=store.title(doc_id),
        snippet=store.snippet(doc_id, max_chars=300),
    )


@app.post("/documents/batch")
def get_documents_batch(dataset: str, doc_ids: list[str]):
    if not _ensure_loaded(dataset):
        raise HTTPException(status_code=404, detail=f"Dataset '{dataset}' not loaded.")
    store = _registry[dataset]["store"]
    # Single read-by-ID round-trip for the top-K display documents.
    found = store.get_many(doc_ids)
    out = []
    for d in doc_ids:
        entry = found.get(d)
        if entry:
            text  = entry.get("text", "")
            title = entry.get("title") or text[:60] + "..."
            snippet = text[:200] + ("..." if len(text) > 200 else "")
        else:
            text, title, snippet = "", d, ""
        # `content` is the FULL original document text for inline display on the UI.
        out.append({"doc_id": d, "title": title, "snippet": snippet, "content": text})
    return out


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
