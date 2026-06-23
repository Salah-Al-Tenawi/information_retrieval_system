from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from enum import Enum
import gzip
import pickle
import logging
from pathlib import Path
import os


def _read_pickle(path):
    """Load a pickle that may be gzip-compressed (auto-detect via magic header),
    so compressed and legacy uncompressed index files both load."""
    with open(path, "rb") as f:
        magic = f.read(2)
    opener = gzip.open if magic == b"\x1f\x8b" else open
    with opener(path, "rb") as f:
        return pickle.load(f)


app = FastAPI(title="Retrieval Service", version="1.0.0")
logger = logging.getLogger("retrieval")

# Absolute path so it works regardless of working directory
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
INDEXES_DIR = Path(os.getenv("INDEXES_DIR", str(_PROJECT_ROOT / "data" / "indexes")))
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

# dataset -> { model_name -> retriever }
_retrievers: dict[str, dict] = {}
# dataset -> set of available model names
_available: dict[str, set[str]] = {}


class ModelType(str, Enum):
    tfidf = "tfidf"
    bm25 = "bm25"
    bert = "bert"
    word2vec = "word2vec"
    hybrid_serial = "hybrid_serial"
    hybrid_parallel = "hybrid_parallel"


class SearchRequest(BaseModel):
    query: str
    dataset: str
    model: ModelType = ModelType.tfidf
    top_k: int = 10
    bm25_k1: float = 1.5
    bm25_b: float = 0.75
    fusion: str = "rrf"                          # hybrid_parallel: "rrf" | "linear"
    fusion_weights: list[float] | None = None    # linear weights, order: [tfidf, bm25, bert, word2vec]


class SearchResponse(BaseModel):
    query: str
    model: str
    dataset: str
    results: list[dict]


class LoadResponse(BaseModel):
    status: str
    dataset: str
    loaded_models: list[str]
    skipped_models: list[str]


def _load_tfidf(base: Path, dataset: str) -> bool:
    try:
        from scipy.sparse import load_npz
        from retrievers.vsm_tfidf import VSMRetriever
        meta = _read_pickle(base / "tfidf.meta.pkl")
        matrix = load_npz(str(base / "tfidf.matrix.npz"))
        _retrievers[dataset]["tfidf"] = VSMRetriever(meta["vectorizer"], matrix, meta["doc_ids"])
        return True
    except Exception as e:
        logger.warning(f"[{dataset}] TF-IDF load failed: {e}")
        return False


def _load_bm25(base: Path, dataset: str) -> bool:
    try:
        from retrievers.bm25_retriever import BM25Retriever
        data = _read_pickle(base / "bm25.pkl")
        # Load the pre-built fast bm25s index if present (built by
        # data/build_bm25s.py); otherwise BM25Retriever builds it on the fly.
        index = None
        idx_dir = base / "bm25s_index"
        if idx_dir.exists():
            import bm25s
            index = bm25s.BM25.load(str(idx_dir))
        _retrievers[dataset]["bm25"] = BM25Retriever(
            data["tokenized_docs"], data["doc_ids"], data["k1"], data["b"], index=index
        )
        return True
    except Exception as e:
        logger.warning(f"[{dataset}] BM25 load failed: {e}")
        return False


def _load_bert(base: Path, dataset: str) -> bool:
    try:
        import faiss
        from retrievers.embedding.bert import BERTRetriever
        faiss_path = base / "vector.faiss"
        meta_path = base / "vector.meta.pkl"
        if not faiss_path.exists() or not meta_path.exists():
            logger.info(f"[{dataset}] FAISS index not found — skipping BERT. Run build_vector_index.py first.")
            return False
        index = faiss.read_index(str(faiss_path))
        meta = _read_pickle(meta_path)
        _retrievers[dataset]["bert"] = BERTRetriever(EMBEDDING_MODEL, index, meta["doc_ids"])
        return True
    except Exception as e:
        logger.warning(f"[{dataset}] BERT load failed: {e}")
        return False


def _load_word2vec(base: Path, dataset: str) -> bool:
    try:
        import numpy as np
        from gensim.models import KeyedVectors
        from retrievers.embedding.word2vec import Word2VecRetriever
        kv_path   = base / "word2vec.kv"
        vecs_path = base / "word2vec.vecs.npy"
        ids_path  = base / "word2vec.ids.pkl"
        if not (kv_path.exists() and vecs_path.exists() and ids_path.exists()):
            logger.info(f"[{dataset}] Word2Vec files not found — run build_word2vec.py first.")
            return False
        wv   = KeyedVectors.load(str(kv_path))
        vecs = np.load(str(vecs_path))
        ids = _read_pickle(ids_path)
        _retrievers[dataset]["word2vec"] = Word2VecRetriever(wv, vecs, ids)
        return True
    except Exception as e:
        logger.warning(f"[{dataset}] Word2Vec load failed: {e}")
        return False


def _build_hybrids(dataset: str) -> list[str]:
    from retrievers.hybrid.serial import HybridSerialRetriever
    from retrievers.hybrid.parallel import HybridParallelRetriever

    loaded = []
    r = _retrievers[dataset]
    has_tfidf = "tfidf" in r
    has_bm25 = "bm25" in r
    has_bert = "bert" in r

    # Serial: BM25 → BERT rerank (fallback: TF-IDF → BM25)
    if has_bm25 and has_bert:
        r["hybrid_serial"] = HybridSerialRetriever(first=r["bm25"], second=r["bert"], candidate_k=100)
        loaded.append("hybrid_serial")
    elif has_tfidf and has_bm25:
        r["hybrid_serial"] = HybridSerialRetriever(first=r["tfidf"], second=r["bm25"], candidate_k=100)
        loaded.append("hybrid_serial")

    # Parallel: all available retrievers fused via RRF
    # (includes both embedding types — BERT + Word2Vec — per requirements)
    parallel_retrievers = [v for k, v in r.items() if k in ("tfidf", "bm25", "bert", "word2vec")]
    if len(parallel_retrievers) >= 2:
        r["hybrid_parallel"] = HybridParallelRetriever(retrievers=parallel_retrievers, fusion="rrf")
        loaded.append("hybrid_parallel")

    return loaded


@app.get("/health")
def health():
    return {"status": "ok", "service": "retrieval"}


@app.post("/load/{dataset}", response_model=LoadResponse)
def load_dataset(dataset: str):
    base = INDEXES_DIR / dataset
    if not base.exists():
        raise HTTPException(status_code=404, detail=f"No index directory for '{dataset}'. Run indexing first.")

    _retrievers[dataset] = {}
    loaded, skipped = [], []

    for name, loader in [("tfidf", _load_tfidf), ("bm25", _load_bm25),
                         ("bert", _load_bert), ("word2vec", _load_word2vec)]:
        if loader(base, dataset):
            loaded.append(name)
        else:
            skipped.append(name)

    loaded += _build_hybrids(dataset)
    _available[dataset] = set(loaded)

    logger.info(f"[{dataset}] Loaded: {loaded} | Skipped: {skipped}")
    return LoadResponse(status="loaded", dataset=dataset, loaded_models=loaded, skipped_models=skipped)


@app.get("/available/{dataset}")
def get_available(dataset: str):
    return {"dataset": dataset, "models": list(_available.get(dataset, set()))}


@app.post("/search", response_model=SearchResponse)
def search(req: SearchRequest):
    if req.dataset not in _retrievers:
        raise HTTPException(status_code=404, detail=f"Dataset '{req.dataset}' not loaded. Call /load/{req.dataset} first.")

    retriever = _retrievers[req.dataset].get(req.model.value)
    if retriever is None:
        available = list(_available.get(req.dataset, set()))
        raise HTTPException(status_code=400, detail=f"Model '{req.model}' not available for '{req.dataset}'. Available: {available}")

    if req.model == ModelType.bm25:
        results = retriever.retrieve(req.query, top_k=req.top_k, k1=req.bm25_k1, b=req.bm25_b)
    elif req.model == ModelType.hybrid_parallel:
        results = retriever.retrieve(req.query, top_k=req.top_k,
                                     fusion=req.fusion, weights=req.fusion_weights)
    else:
        results = retriever.retrieve(req.query, top_k=req.top_k)

    return SearchResponse(
        query=req.query,
        model=req.model.value,
        dataset=req.dataset,
        results=[r.to_dict() for r in results],
    )


@app.on_event("startup")
def _auto_load_datasets() -> None:
    """Pre-load datasets named in AUTO_LOAD_DATASETS at startup (in a background
    thread, so /health is up immediately). Indexes are read pre-built from disk
    — nothing is trained at query time, and there's no first-query delay."""
    names = [n.strip() for n in os.getenv("AUTO_LOAD_DATASETS", "").split(",") if n.strip()]
    if not names:
        return
    import threading

    def _bg() -> None:
        for ds in names:
            try:
                if (INDEXES_DIR / ds).exists():
                    logger.info(f"[startup] auto-loading '{ds}' ...")
                    load_dataset(ds)
            except Exception as e:
                logger.warning(f"[startup] auto-load '{ds}' failed: {e}")

    threading.Thread(target=_bg, daemon=True).start()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003)
