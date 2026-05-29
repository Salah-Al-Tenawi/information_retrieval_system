from ..base import BaseRetriever, RetrievalResult


class HybridSerialRetriever(BaseRetriever):
    """
    Serial (cascade) hybrid: first retriever produces candidates,
    second retriever re-ranks those candidates.
    """

    def __init__(self, first: BaseRetriever, second: BaseRetriever, candidate_k: int = 100):
        self._first = first
        self._second = second
        self._candidate_k = candidate_k

    def retrieve(self, query: str, top_k: int = 10) -> list[RetrievalResult]:
        candidates = self._first.retrieve(query, top_k=self._candidate_k)
        # second retriever re-scores only candidates
        reranked = self._second.retrieve(query, top_k=top_k)
        candidate_ids = {r.doc_id for r in candidates}
        filtered = [r for r in reranked if r.doc_id in candidate_ids]
        for i, r in enumerate(filtered):
            r.rank = i + 1
        return filtered[:top_k]
