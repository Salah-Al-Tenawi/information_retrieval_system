import math


def average_precision(retrieved: list[str], relevant: set[str]) -> float:
    if not relevant:
        return 0.0
    hits = 0
    precision_sum = 0.0
    for i, doc_id in enumerate(retrieved, start=1):
        if doc_id in relevant:
            hits += 1
            precision_sum += hits / i
    return precision_sum / len(relevant)


def mean_average_precision(
    results_per_query: list[list[str]],
    qrels: list[set[str]],
) -> float:
    aps = [average_precision(r, q) for r, q in zip(results_per_query, qrels)]
    return sum(aps) / len(aps) if aps else 0.0


def recall(retrieved: list[str], relevant: set[str]) -> float:
    if not relevant:
        return 0.0
    return len(set(retrieved) & relevant) / len(relevant)


def precision_at_k(retrieved: list[str], relevant: set[str], k: int = 10) -> float:
    top_k = retrieved[:k]
    return len(set(top_k) & relevant) / k if k > 0 else 0.0


def dcg(retrieved: list[str], relevant: set[str], k: int | None = None) -> float:
    results = retrieved[:k] if k else retrieved
    return sum(
        1.0 / math.log2(i + 2)
        for i, doc_id in enumerate(results)
        if doc_id in relevant
    )


def ndcg(retrieved: list[str], relevant: set[str], k: int | None = None) -> float:
    actual = dcg(retrieved, relevant, k)
    ideal_list = list(relevant) + [""] * max(0, (k or len(retrieved)) - len(relevant))
    ideal = dcg(ideal_list, relevant, k)
    return actual / ideal if ideal > 0 else 0.0


def evaluate_run(
    results_per_query: list[list[str]],
    qrels: list[set[str]],
) -> dict:
    map_score = mean_average_precision(results_per_query, qrels)
    recalls = [recall(r, q) for r, q in zip(results_per_query, qrels)]
    p10s = [precision_at_k(r, q, k=10) for r, q in zip(results_per_query, qrels)]
    ndcgs = [ndcg(r, q) for r, q in zip(results_per_query, qrels)]

    return {
        "MAP": round(map_score, 4),
        "Recall": round(sum(recalls) / len(recalls), 4) if recalls else 0.0,
        "P@10": round(sum(p10s) / len(p10s), 4) if p10s else 0.0,
        "nDCG": round(sum(ndcgs) / len(ndcgs), 4) if ndcgs else 0.0,
        "num_queries": len(results_per_query),
    }
