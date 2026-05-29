import numpy as np
from sklearn.metrics.pairwise import cosine_similarity


def rank_by_cosine(query_vec: np.ndarray, doc_vecs: np.ndarray, doc_ids: list[str], top_k: int = 10) -> list[dict]:
    scores = cosine_similarity(query_vec.reshape(1, -1), doc_vecs).flatten()
    top_indices = np.argsort(scores)[::-1][:top_k]
    return [{"doc_id": doc_ids[i], "score": float(scores[i]), "rank": r + 1} for r, i in enumerate(top_indices)]
