"""
Personalization Service :8009

Builds user profiles from search history and clicked documents,
then re-ranks search results to match user preferences.

Profile = TF-IDF vector over user's historical queries + clicked docs.
Re-ranking = cosine similarity between result and user profile.
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from collections import defaultdict
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from datetime import datetime

app = FastAPI(title="Personalization Service", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# In-memory user profiles
_profiles: dict[str, dict] = {}   # user_id -> profile
_history:  dict[str, list] = defaultdict(list)   # user_id -> [{query, doc_id, ts}]


class RecordInteractionRequest(BaseModel):
    user_id: str
    query: str
    clicked_doc_id: str | None = None
    clicked_snippet: str | None = None


class ReRankRequest(BaseModel):
    user_id: str
    results: list[dict]   # [{doc_id, score, rank, snippet, title, ...}]
    top_k: int = 10


class UserProfileResponse(BaseModel):
    user_id: str
    num_interactions: int
    top_terms: list[str]
    recent_queries: list[str]


def _build_profile(user_id: str) -> None:
    history = _history.get(user_id, [])
    if not history:
        _profiles[user_id] = {"vector": None, "vectorizer": None, "texts": []}
        return

    texts = []
    for h in history:
        texts.append(h["query"])
        if h.get("snippet"):
            texts.append(h["snippet"])

    if len(set(texts)) < 2:
        texts = texts * 3  # pad for vectorizer min_df

    vec = TfidfVectorizer(max_features=1000, stop_words="english")
    try:
        matrix = vec.fit_transform(texts)
        profile_vec = matrix.mean(axis=0)
        _profiles[user_id] = {
            "vector": np.asarray(profile_vec),
            "vectorizer": vec,
            "texts": texts,
        }
    except Exception:
        _profiles[user_id] = {"vector": None, "vectorizer": None, "texts": texts}


@app.get("/health")
def health():
    return {"status": "ok", "service": "personalization"}


@app.post("/record")
def record_interaction(req: RecordInteractionRequest):
    _history[req.user_id].append({
        "query": req.query,
        "doc_id": req.clicked_doc_id,
        "snippet": req.clicked_snippet,
        "ts": datetime.now().isoformat(),
    })
    _build_profile(req.user_id)
    return {"status": "recorded", "user_id": req.user_id,
            "interactions": len(_history[req.user_id])}


@app.post("/rerank")
def rerank(req: ReRankRequest):
    profile = _profiles.get(req.user_id)

    if not profile or profile["vector"] is None or not req.results:
        return {"results": req.results[:req.top_k], "personalized": False}

    vec: TfidfVectorizer = profile["vectorizer"]
    p_vec: np.ndarray = profile["vector"]

    # Score each result against user profile
    scored = []
    for res in req.results:
        text = f"{res.get('title','')} {res.get('snippet','')}"
        try:
            r_vec = vec.transform([text])
            personal_score = float(cosine_similarity(p_vec, r_vec)[0][0])
        except Exception:
            personal_score = 0.0

        original_score = float(res.get("score", 0.0))
        # Blend: 70% retrieval score + 30% personal score
        combined = 0.7 * original_score + 0.3 * personal_score
        scored.append({**res, "personal_score": round(personal_score, 4),
                       "combined_score": round(combined, 4)})

    # Normalize combined scores to original scale
    if scored:
        max_c = max(r["combined_score"] for r in scored) or 1.0
        for r in scored:
            r["score"] = round(r["combined_score"] / max_c * max(
                res.get("score", 1.0) for res in req.results), 4)

    scored.sort(key=lambda x: x["combined_score"], reverse=True)
    for i, r in enumerate(scored):
        r["rank"] = i + 1

    return {"results": scored[:req.top_k], "personalized": True,
            "user_id": req.user_id, "interactions": len(_history[req.user_id])}


@app.get("/profile/{user_id}", response_model=UserProfileResponse)
def get_profile(user_id: str):
    history = _history.get(user_id, [])
    profile = _profiles.get(user_id, {})
    vec: TfidfVectorizer | None = profile.get("vectorizer")
    top_terms: list[str] = []
    if vec and profile.get("vector") is not None:
        p_arr = np.asarray(profile["vector"]).flatten()
        fn = vec.get_feature_names_out()
        top_idx = p_arr.argsort()[::-1][:10]
        top_terms = [fn[i] for i in top_idx if i < len(fn)]
    return UserProfileResponse(
        user_id=user_id,
        num_interactions=len(history),
        top_terms=top_terms,
        recent_queries=[h["query"] for h in history[-5:]],
    )


@app.delete("/profile/{user_id}")
def clear_profile(user_id: str):
    _history.pop(user_id, None)
    _profiles.pop(user_id, None)
    return {"status": "cleared", "user_id": user_id}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8009)
