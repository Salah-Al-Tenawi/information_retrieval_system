import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.feature_extraction.text import TfidfVectorizer
from .base import BaseRetriever, RetrievalResult


class VSMRetriever(BaseRetriever):
    """Vector Space Model with TF-IDF and cosine similarity."""

    def __init__(self, vectorizer: TfidfVectorizer, matrix, doc_ids: list[str]):
        self._vectorizer = vectorizer
        self._matrix = matrix
        self._doc_ids = doc_ids

    def retrieve(self, query: str, top_k: int = 10) -> list[RetrievalResult]:
        q_vec = self._vectorizer.transform([query])
        scores = cosine_similarity(q_vec, self._matrix).flatten()
        top_indices = np.argsort(scores)[::-1][:top_k]
        return [
            RetrievalResult(doc_id=self._doc_ids[i], score=float(scores[i]), rank=r + 1)
            for r, i in enumerate(top_indices)
            if scores[i] > 0
        ]
