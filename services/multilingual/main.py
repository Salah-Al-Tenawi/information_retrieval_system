"""
Multilingual Retrieval Service :8007

Supports queries and documents in multiple languages using
multilingual sentence-transformers. Detects query language
and encodes with paraphrase-multilingual-MiniLM-L12-v2
which supports 50+ languages.
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import numpy as np
import faiss
import pickle
import os
from pathlib import Path
from sentence_transformers import SentenceTransformer
from langdetect import detect, LangDetectException

app = FastAPI(title="Multilingual Retrieval Service", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
INDEXES_DIR   = Path(os.getenv("INDEXES_DIR", str(_PROJECT_ROOT / "data" / "indexes")))

_model: SentenceTransformer | None = None
_indexes: dict[str, dict] = {}   # dataset -> {index, doc_ids, dim}


def _get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        _model = SentenceTransformer(MODEL_NAME)
    return _model


def detect_language(text: str) -> str:
    try:
        return detect(text)
    except LangDetectException:
        return "en"


class BuildRequest(BaseModel):
    dataset: str
    doc_ids: list[str]
    texts: list[str]


class SearchRequest(BaseModel):
    query: str
    dataset: str
    top_k: int = 10


class SearchResponse(BaseModel):
    query: str
    detected_language: str
    dataset: str
    results: list[dict]


@app.get("/health")
def health():
    return {"status": "ok", "service": "multilingual"}


@app.post("/build")
def build_index(req: BuildRequest):
    model = _get_model()
    dim = model.get_sentence_embedding_dimension()

    vecs = model.encode(req.texts, normalize_embeddings=True,
                        show_progress_bar=True, batch_size=64).astype(np.float32)
    index = faiss.IndexFlatIP(dim)
    index.add(vecs)

    _indexes[req.dataset] = {"index": index, "doc_ids": req.doc_ids, "dim": dim}

    # Persist
    out = INDEXES_DIR / req.dataset
    out.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(out / "multilingual.faiss"))
    with open(out / "multilingual.meta.pkl", "wb") as f:
        pickle.dump({"doc_ids": req.doc_ids, "dim": dim}, f)

    return {"status": "built", "dataset": req.dataset, "num_docs": len(req.doc_ids)}


@app.post("/load/{dataset}")
def load_index(dataset: str):
    path = INDEXES_DIR / dataset
    faiss_path = path / "multilingual.faiss"
    meta_path  = path / "multilingual.meta.pkl"
    if not faiss_path.exists():
        raise HTTPException(status_code=404, detail=f"No multilingual index for '{dataset}'")
    index = faiss.read_index(str(faiss_path))
    with open(meta_path, "rb") as f:
        meta = pickle.load(f)
    _indexes[dataset] = {"index": index, "doc_ids": meta["doc_ids"], "dim": meta["dim"]}
    return {"status": "loaded", "dataset": dataset, "num_docs": len(meta["doc_ids"])}


@app.post("/search", response_model=SearchResponse)
def search(req: SearchRequest):
    if req.dataset not in _indexes:
        raise HTTPException(status_code=404, detail=f"Dataset '{req.dataset}' not loaded")

    lang = detect_language(req.query)
    model = _get_model()
    q_vec = model.encode([req.query], normalize_embeddings=True).astype(np.float32)

    entry = _indexes[req.dataset]
    scores, indices = entry["index"].search(q_vec, req.top_k)

    results = [
        {"doc_id": entry["doc_ids"][i], "score": float(scores[0][r]), "rank": r + 1}
        for r, i in enumerate(indices[0]) if i != -1
    ]
    return SearchResponse(query=req.query, detected_language=lang,
                          dataset=req.dataset, results=results)


@app.get("/languages")
def supported_languages():
    return {
        "model": MODEL_NAME,
        "languages": ["en", "ar", "fr", "de", "es", "zh", "ja", "ko", "ru",
                      "it", "pt", "nl", "tr", "pl", "sv", "and 35+ more"],
        "note": "Query in any language, retrieves across multilingual corpus"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8007)
