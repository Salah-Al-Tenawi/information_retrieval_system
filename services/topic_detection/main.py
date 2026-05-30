"""
Topic Detection Service :8008

Uses Latent Dirichlet Allocation (LDA) to discover latent topics
in a corpus and assign topic distributions to documents and queries.
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import pickle
import numpy as np
from pathlib import Path
import os
from sklearn.decomposition import LatentDirichletAllocation
from sklearn.feature_extraction.text import CountVectorizer

app = FastAPI(title="Topic Detection Service", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
INDEXES_DIR   = Path(os.getenv("INDEXES_DIR", str(_PROJECT_ROOT / "data" / "indexes")))

_models: dict[str, dict] = {}   # dataset -> {lda, vectorizer, topic_words, doc_topics, doc_ids}


class TrainRequest(BaseModel):
    dataset: str
    doc_ids: list[str]
    texts: list[str]
    n_topics: int = 10
    max_features: int = 10000


class TopicQueryRequest(BaseModel):
    text: str
    dataset: str
    top_topics: int = 3


class FilterByTopicRequest(BaseModel):
    doc_ids: list[str]
    dataset: str
    topic_id: int


@app.get("/health")
def health():
    return {"status": "ok", "service": "topic_detection"}


@app.post("/train")
def train(req: TrainRequest):
    vec = CountVectorizer(max_features=req.max_features, stop_words="english",
                          max_df=0.95, min_df=2)
    X = vec.fit_transform(req.texts)

    lda = LatentDirichletAllocation(
        n_components=req.n_topics, max_iter=20,
        learning_method="online", random_state=42, n_jobs=-1,
    )
    doc_topic_dist = lda.fit_transform(X)

    feature_names = vec.get_feature_names_out()
    topic_words = []
    for comp in lda.components_:
        top_idx = comp.argsort()[::-1][:10]
        topic_words.append([feature_names[i] for i in top_idx])

    _models[req.dataset] = {
        "lda": lda, "vectorizer": vec,
        "topic_words": topic_words,
        "doc_topics": doc_topic_dist,
        "doc_ids": req.doc_ids,
    }

    # Persist
    out = INDEXES_DIR / req.dataset
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "lda.pkl", "wb") as f:
        pickle.dump(_models[req.dataset], f)

    topics = [{"id": i, "words": words} for i, words in enumerate(topic_words)]
    return {"status": "trained", "dataset": req.dataset,
            "n_topics": req.n_topics, "topics": topics}


@app.post("/load/{dataset}")
def load_model(dataset: str):
    path = INDEXES_DIR / dataset / "lda.pkl"
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"No LDA model for '{dataset}'")
    with open(path, "rb") as f:
        _models[dataset] = pickle.load(f)
    return {"status": "loaded", "dataset": dataset}


@app.get("/topics/{dataset}")
def get_topics(dataset: str):
    if dataset not in _models:
        raise HTTPException(status_code=404, detail=f"Dataset '{dataset}' not trained")
    words = _models[dataset]["topic_words"]
    return {"topics": [{"id": i, "words": w, "label": w[0].title()}
                       for i, w in enumerate(words)]}


@app.post("/detect")
def detect_topics(req: TopicQueryRequest):
    if req.dataset not in _models:
        raise HTTPException(status_code=404, detail=f"Dataset '{req.dataset}' not trained")
    m = _models[req.dataset]
    X = m["vectorizer"].transform([req.text])
    dist = m["lda"].transform(X)[0]
    top_idx = np.argsort(dist)[::-1][:req.top_topics]
    return {
        "text": req.text,
        "topics": [
            {"id": int(i), "probability": round(float(dist[i]), 4),
             "words": m["topic_words"][i]}
            for i in top_idx
        ]
    }


@app.post("/filter")
def filter_by_topic(req: FilterByTopicRequest):
    if req.dataset not in _models:
        raise HTTPException(status_code=404, detail=f"Dataset '{req.dataset}' not trained")
    m = _models[req.dataset]
    id_to_idx = {did: i for i, did in enumerate(m["doc_ids"])}
    filtered = []
    for doc_id in req.doc_ids:
        idx = id_to_idx.get(doc_id)
        if idx is not None:
            topic_prob = float(m["doc_topics"][idx][req.topic_id])
            filtered.append({"doc_id": doc_id, "topic_probability": round(topic_prob, 4)})
    filtered.sort(key=lambda x: x["topic_probability"], reverse=True)
    return {"topic_id": req.topic_id, "topic_words": m["topic_words"][req.topic_id],
            "docs": filtered}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8008)
