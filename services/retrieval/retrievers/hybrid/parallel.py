from ..base import BaseRetriever, RetrievalResult
from .fusion import reciprocal_rank_fusion, linear_combination


class HybridParallelRetriever(BaseRetriever):
    """
    Parallel hybrid: all retrievers run simultaneously,
    results merged via Reciprocal Rank Fusion (default) or linear combination.
    """

    def __init__(
        self,
        retrievers: list[BaseRetriever],
        fusion: str = "rrf",
        weights: list[float] | None = None,
    ):
        self._retrievers = retrievers
        self._fusion = fusion
        self._weights = weights

    def retrieve(self, query: str, top_k: int = 10) -> list[RetrievalResult]:
        all_results = [r.retrieve(query, top_k=top_k * 2) for r in self._retrievers]

        if self._fusion == "linear":
            merged = linear_combination(all_results, weights=self._weights, top_k=top_k)
        else:
            merged = reciprocal_rank_fusion(all_results)[:top_k]

        return merged
