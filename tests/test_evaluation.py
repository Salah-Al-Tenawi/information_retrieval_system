import sys
sys.path.insert(0, "services/ranking")

from evaluators.metrics import average_precision, ndcg, precision_at_k, recall, evaluate_run


RELEVANT = {"d1", "d3", "d5"}
RETRIEVED = ["d1", "d2", "d3", "d4", "d5", "d6", "d7", "d8", "d9", "d10"]


def test_average_precision():
    ap = average_precision(RETRIEVED, RELEVANT)
    assert 0 < ap <= 1


def test_precision_at_10():
    p10 = precision_at_k(RETRIEVED, RELEVANT, k=10)
    assert p10 == 3 / 10


def test_recall():
    r = recall(RETRIEVED, RELEVANT)
    assert r == 1.0


def test_ndcg():
    score = ndcg(RETRIEVED, RELEVANT)
    assert 0 < score <= 1


def test_evaluate_run():
    results = evaluate_run([RETRIEVED], [RELEVANT])
    assert "MAP" in results
    assert "nDCG" in results
    assert results["num_queries"] == 1
