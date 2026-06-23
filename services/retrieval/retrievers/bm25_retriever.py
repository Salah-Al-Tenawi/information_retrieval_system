import bm25s
from .base import BaseRetriever, RetrievalResult


class BM25Retriever(BaseRetriever):
    """BM25 retriever backed by the `bm25s` library (vectorised, ~100x faster
    than a pure-Python loop over the corpus). k1/b stay tunable — changing them
    rebuilds the (fast) bm25s index from the stored tokenised docs."""

    def __init__(self, tokenized_docs: list[list[str]], doc_ids: list[str],
                 k1: float = 1.5, b: float = 0.75, index: "bm25s.BM25 | None" = None):
        self._tokenized_docs = tokenized_docs
        self._doc_ids = doc_ids
        self._k1 = k1
        self._b = b
        # Use a pre-built (disk-loaded) index when available; else build now.
        self._bm25 = index if index is not None else self._build(k1, b)

    def _build(self, k1: float, b: float) -> "bm25s.BM25":
        bm = bm25s.BM25(k1=k1, b=b)
        bm.index(self._tokenized_docs, show_progress=False)
        return bm

    def update_params(self, k1: float, b: float) -> None:
        if k1 != self._k1 or b != self._b:
            self._k1 = k1
            self._b = b
            self._bm25 = self._build(k1, b)   # bm25s rebuild is fast

    def retrieve(self, query: str, top_k: int = 10,
                 k1: float | None = None, b: float | None = None) -> list[RetrievalResult]:
        if k1 is not None or b is not None:
            self.update_params(k1 if k1 is not None else self._k1,
                               b if b is not None else self._b)
        tokens = query.split()
        if not tokens:
            return []
        k = min(top_k, len(self._doc_ids))
        # n_threads=1: avoid bm25s spawning a thread pool per call — under
        # uvicorn each request runs on a different worker thread, so pool
        # setup (~2s) would otherwise be paid on every query.
        results, scores = self._bm25.retrieve([tokens], k=k, show_progress=False, n_threads=1)
        out = []
        for rank, (idx, score) in enumerate(zip(results[0], scores[0])):
            if score > 0:
                out.append(RetrievalResult(
                    doc_id=self._doc_ids[int(idx)], score=float(score), rank=rank + 1))
        return out
