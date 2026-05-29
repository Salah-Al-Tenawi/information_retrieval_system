import pytest
from evaluators.metrics import (
    average_precision,
    mean_average_precision,
    recall,
    precision_at_k,
    ndcg,
    evaluate_run,
)

RELEVANT = {"d1", "d3", "d5"}
RELEVANT_LIST = ["d1", "d3", "d5"]   # deterministic order for ideal-retrieval tests
RETRIEVED = ["d1", "d2", "d3", "d4", "d5", "d6", "d7", "d8", "d9", "d10"]
RETRIEVED_NONE = ["d6", "d7", "d8", "d9", "d10"]


# --- Average Precision ---

def test_ap_perfect():
    assert average_precision(RELEVANT_LIST, RELEVANT) == 1.0


def test_ap_zero():
    assert average_precision(RETRIEVED_NONE, RELEVANT) == 0.0


def test_ap_partial():
    ap = average_precision(RETRIEVED, RELEVANT)
    assert 0.0 < ap < 1.0


def test_ap_empty_relevant():
    assert average_precision(RETRIEVED, set()) == 0.0


# --- Recall ---

def test_recall_full():
    assert recall(RETRIEVED, RELEVANT) == 1.0


def test_recall_none():
    assert recall(RETRIEVED_NONE, RELEVANT) == 0.0


def test_recall_partial():
    assert recall(["d1", "d2"], RELEVANT) == pytest.approx(1 / 3, abs=1e-6)


def test_recall_empty_relevant():
    assert recall(RETRIEVED, set()) == 0.0


# --- Precision@K ---

def test_p10_correct():
    assert precision_at_k(RETRIEVED, RELEVANT, k=10) == pytest.approx(3 / 10, abs=1e-9)


def test_p5_correct():
    # RETRIEVED[:5] = [d1, d2, d3, d4, d5] — all 3 relevant docs appear → P@5 = 3/5
    assert precision_at_k(RETRIEVED, RELEVANT, k=5) == pytest.approx(3 / 5, abs=1e-9)


# --- nDCG ---

def test_ndcg_range():
    score = ndcg(RETRIEVED, RELEVANT)
    assert 0.0 <= score <= 1.0


def test_ndcg_perfect():
    # Use deterministic list, not set iteration order
    retrieved = RELEVANT_LIST + ["x", "y"]
    assert ndcg(retrieved, RELEVANT) == pytest.approx(1.0, abs=1e-9)


def test_ndcg_zero():
    assert ndcg(RETRIEVED_NONE, RELEVANT) == 0.0


# --- MAP ---

def test_map_single_query():
    map_score = mean_average_precision([RETRIEVED], [RELEVANT])
    ap = average_precision(RETRIEVED, RELEVANT)
    assert map_score == pytest.approx(ap, abs=1e-9)


def test_map_multiple_queries():
    r1, r2 = ["d1", "d2", "d3"], ["d5", "d6", "d7"]
    rel1, rel2 = {"d1", "d3"}, {"d5"}
    map_score = mean_average_precision([r1, r2], [rel1, rel2])
    assert 0.0 < map_score <= 1.0


# --- Full evaluate_run ---

def test_evaluate_run_keys():
    result = evaluate_run([RETRIEVED], [RELEVANT])
    assert set(result.keys()) == {"MAP", "Recall", "P@10", "nDCG", "num_queries"}


def test_evaluate_run_num_queries():
    result = evaluate_run([RETRIEVED, RETRIEVED], [RELEVANT, RELEVANT])
    assert result["num_queries"] == 2


def test_evaluate_run_values_in_range():
    result = evaluate_run([RETRIEVED], [RELEVANT])
    for key in ("MAP", "Recall", "P@10", "nDCG"):
        assert 0.0 <= result[key] <= 1.0
