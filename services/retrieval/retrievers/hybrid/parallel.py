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

    def retrieve(
        self,
        query: str,
        top_k: int = 10,
        fusion: str | None = None,
        weights: list[float] | None = None,
    ) -> list[RetrievalResult]:
        all_results = [r.retrieve(query, top_k=top_k * 2) for r in self._retrievers]

        # Per-request overrides (from the UI); fall back to construction defaults.
        use_fusion = fusion or self._fusion
        use_weights = weights if (weights and len(weights) == len(self._retrievers)) else self._weights

        if use_fusion == "linear":
            merged = linear_combination(all_results, weights=use_weights, top_k=top_k)
        else:
            merged = reciprocal_rank_fusion(all_results)[:top_k]

        return merged
