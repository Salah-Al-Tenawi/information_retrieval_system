from ..base import RetrievalResult


def reciprocal_rank_fusion(
    results_list: list[list[RetrievalResult]], k: int = 60
) -> list[RetrievalResult]:
    """RRF: combines ranked lists from multiple retrievers."""
    scores: dict[str, float] = {}
    for results in results_list:
        for result in results:
            scores[result.doc_id] = scores.get(result.doc_id, 0.0) + 1.0 / (k + result.rank)

    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    return [
        RetrievalResult(doc_id=doc_id, score=score, rank=i + 1)
        for i, (doc_id, score) in enumerate(ranked)
    ]


def linear_combination(
    results_list: list[list[RetrievalResult]],
    weights: list[float] | None = None,
    top_k: int = 10,
) -> list[RetrievalResult]:
    """Weighted linear combination of normalized scores."""
    if weights is None:
        weights = [1.0 / len(results_list)] * len(results_list)

    all_docs: set[str] = set()
    for results in results_list:
        all_docs.update(r.doc_id for r in results)

    score_maps = []
    for results in results_list:
        m = {r.doc_id: r.score for r in results}
        max_s = max(m.values(), default=1.0)
        score_maps.append({doc_id: m.get(doc_id, 0.0) / max_s for doc_id in all_docs})

    combined: dict[str, float] = {}
    for doc_id in all_docs:
        combined[doc_id] = sum(w * sm[doc_id] for w, sm in zip(weights, score_maps))

    ranked = sorted(combined.items(), key=lambda x: x[1], reverse=True)[:top_k]
    return [
        RetrievalResult(doc_id=doc_id, score=score, rank=i + 1)
        for i, (doc_id, score) in enumerate(ranked)
    ]
