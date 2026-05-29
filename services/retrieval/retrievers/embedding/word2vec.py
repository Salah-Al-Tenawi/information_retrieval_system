import numpy as np
from gensim.models import KeyedVectors
from sklearn.metrics.pairwise import cosine_similarity
from ..base import BaseRetriever, RetrievalResult


class Word2VecRetriever(BaseRetriever):
    """Average Word2Vec embedding retrieval with cosine similarity."""

    def __init__(self, keyed_vectors: KeyedVectors, doc_vectors: np.ndarray, doc_ids: list[str]):
        self._wv = keyed_vectors
        self._doc_vectors = doc_vectors  # shape: (N, dim)
        self._doc_ids = doc_ids

    def _embed(self, text: str) -> np.ndarray:
        tokens = [t for t in text.split() if t in self._wv]
        if not tokens:
            return np.zeros(self._wv.vector_size, dtype=np.float32)
        vecs = np.stack([self._wv[t] for t in tokens])
        avg = vecs.mean(axis=0)
        norm = np.linalg.norm(avg)
        return avg / norm if norm > 0 else avg

    def retrieve(self, query: str, top_k: int = 10) -> list[RetrievalResult]:
        q_vec = self._embed(query).reshape(1, -1)
        scores = cosine_similarity(q_vec, self._doc_vectors).flatten()
        top_indices = np.argsort(scores)[::-1][:top_k]
        return [
            RetrievalResult(doc_id=self._doc_ids[i], score=float(scores[i]), rank=r + 1)
            for r, i in enumerate(top_indices)
        ]
