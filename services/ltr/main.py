"""
Learning to Rank Service :8010

Pointwise LTR using GradientBoostingRegressor.
Features per (query, doc) pair:
  - retrieval_score   : original BM25/TF-IDF score
  - doc_length        : normalised document length
  - query_term_overlap: fraction of query terms in document
  - title_match       : query term overlap in title
  - position          : 1/rank (position bias)

Train: POST /train  — provide labelled (query, doc, features, relevance) data
Rank : POST /rank   — re-rank a result list using trained model
"""
from __future__ import annotations

import os
import pickle
from pathlib import Path

import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.preprocessing import StandardScaler

app = FastAPI(title="Learning to Rank Service", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
MODELS_DIR = Path(os.getenv("MODELS_DIR", str(_PROJECT_ROOT / "data" / "ltr_models")))

# dataset -> {model, scaler, feature_names}
_models: dict[str, dict] = {}

FEATURE_NAMES = ["retrieval_score", "doc_length", "query_term_overlap",
                 "title_match", "position"]


# ── Pydantic models ──────────────────────────────────────────────────────────

class TrainSample(BaseModel):
    query: str
    doc_id: str
    retrieval_score: float = 0.0
    doc_length: float = 0.0       # normalised 0-1
    query_term_overlap: float = 0.0
    title_match: float = 0.0
    position: float = 0.0         # 1/rank
    relevance: int = 0            # 0 / 1 / 2


class TrainRequest(BaseModel):
    dataset: str
    samples: list[TrainSample]
    n_estimators: int = 100
    learning_rate: float = 0.1
    max_depth: int = 3


class ResultItem(BaseModel):
    doc_id: str
    score: float
    rank: int
    doc_length: float = 0.5
    query_term_overlap: float = 0.0
    title_match: float = 0.0
    title: str = ""
    snippet: str = ""


class RankRequest(BaseModel):
    query: str
    dataset: str
    results: list[ResultItem]


# ── Helpers ──────────────────────────────────────────────────────────────────

def _extract_features(sample: ResultItem, query: str) -> list[float]:
    q_terms = set(query.lower().split())
    snippet_terms = set(sample.snippet.lower().split()) if sample.snippet else set()
    title_terms  = set(sample.title.lower().split())  if sample.title  else set()

    overlap = len(q_terms & snippet_terms) / max(len(q_terms), 1)
    title_m = len(q_terms & title_terms)  / max(len(q_terms), 1)
    position = 1.0 / max(sample.rank, 1)

    return [sample.score, sample.doc_length, overlap, title_m, position]


def _save_model(dataset: str) -> None:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    with open(MODELS_DIR / f"{dataset}.pkl", "wb") as f:
        pickle.dump(_models[dataset], f)


def _load_model(dataset: str) -> None:
    path = MODELS_DIR / f"{dataset}.pkl"
    if not path.exists():
        raise HTTPException(404, f"No LTR model for dataset '{dataset}'")
    with open(path, "rb") as f:
        _models[dataset] = pickle.load(f)


# ── Endpoints ────────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    return {"status": "ok", "service": "ltr"}


@app.post("/train")
def train(req: TrainRequest):
    if len(req.samples) < 5:
        raise HTTPException(400, "Need at least 5 training samples")

    X = np.array([
        [s.retrieval_score, s.doc_length, s.query_term_overlap,
         s.title_match, s.position]
        for s in req.samples
    ], dtype=np.float32)
    y = np.array([s.relevance for s in req.samples], dtype=np.float32)

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    model = GradientBoostingRegressor(
        n_estimators=req.n_estimators,
        learning_rate=req.learning_rate,
        max_depth=req.max_depth,
        random_state=42,
    )
    model.fit(X_scaled, y)

    _models[req.dataset] = {"model": model, "scaler": scaler}
    _save_model(req.dataset)

    importances = dict(zip(FEATURE_NAMES, model.feature_importances_.tolist()))
    return {
        "status": "trained",
        "dataset": req.dataset,
        "n_samples": len(req.samples),
        "feature_importances": importances,
    }


@app.post("/rank")
def rank(req: RankRequest):
    if req.dataset not in _models:
        try:
            _load_model(req.dataset)
        except HTTPException:
            # No trained model — return results unchanged with a flag
            return {"results": [r.model_dump() for r in req.results],
                    "ltr_applied": False, "reason": "no_model"}

    entry = _models[req.dataset]
    model: GradientBoostingRegressor = entry["model"]
    scaler: StandardScaler = entry["scaler"]

    features = np.array(
        [_extract_features(r, req.query) for r in req.results],
        dtype=np.float32,
    )
    scores = model.predict(scaler.transform(features))

    ranked = sorted(
        zip(req.results, scores.tolist()),
        key=lambda x: x[1],
        reverse=True,
    )

    results_out = []
    for new_rank, (item, ltr_score) in enumerate(ranked, start=1):
        d = item.model_dump()
        d["original_rank"] = d["rank"]
        d["rank"] = new_rank
        d["ltr_score"] = round(ltr_score, 4)
        results_out.append(d)

    return {"results": results_out, "ltr_applied": True, "dataset": req.dataset}


@app.get("/models")
def list_models():
    loaded = list(_models.keys())
    saved  = [p.stem for p in MODELS_DIR.glob("*.pkl")] if MODELS_DIR.exists() else []
    return {"loaded": loaded, "saved": saved}


@app.delete("/model/{dataset}")
def delete_model(dataset: str):
    _models.pop(dataset, None)
    path = MODELS_DIR / f"{dataset}.pkl"
    if path.exists():
        path.unlink()
    return {"status": "deleted", "dataset": dataset}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8010)
