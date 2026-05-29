import numpy as np
from rank_bm25 import BM25Okapi
from .base import BaseRetriever, RetrievalResult


class BM25Retriever(BaseRetriever):
    """BM25 retriever with runtime-adjustable k1 and b."""

    def __init__(self, tokenized_docs: list[list[str]], doc_ids: list[str], k1: float = 1.5, b: float = 0.75):
        self._tokenized_docs = tokenized_docs
        self._doc_ids = doc_ids
        self._k1 = k1
        self._b = b
        self._bm25 = BM25Okapi(tokenized_docs, k1=k1, b=b)

    def update_params(self, k1: float, b: float) -> None:
        if k1 != self._k1 or b != self._b:
            self._k1 = k1
            self._b = b
            self._bm25 = BM25Okapi(self._tokenized_docs, k1=k1, b=b)

    def retrieve(self, query: str, top_k: int = 10, k1: float | None = None, b: float | None = None) -> list[RetrievalResult]:
        if k1 is not None or b is not None:
            self.update_params(k1 or self._k1, b or self._b)
        tokens = query.split()
        scores = self._bm25.get_scores(tokens)
        top_indices = np.argsort(scores)[::-1][:top_k]
        return [
            RetrievalResult(doc_id=self._doc_ids[i], score=float(scores[i]), rank=r + 1)
            for r, i in enumerate(top_indices)
            if scores[i] > 0
        ]
