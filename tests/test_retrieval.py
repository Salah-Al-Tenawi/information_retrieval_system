import numpy as np
from retrievers.bm25_retriever import BM25Retriever
from retrievers.vsm_tfidf import VSMRetriever
from retrievers.hybrid.fusion import reciprocal_rank_fusion, linear_combination
from retrievers.base import RetrievalResult
from sklearn.feature_extraction.text import TfidfVectorizer


DOCS = [
    ("d1", "information retrieval systems search"),
    ("d2", "machine learning deep neural networks"),
    ("d3", "information systems database management"),
    ("d4", "search engine optimization techniques"),
    ("d5", "natural language processing text mining"),
]

DOC_IDS = [d for d, _ in DOCS]
TEXTS = [t for _, t in DOCS]


def _build_bm25() -> BM25Retriever:
    tokenized = [t.split() for t in TEXTS]
    return BM25Retriever(tokenized, DOC_IDS)


def _build_vsm() -> VSMRetriever:
    vec = TfidfVectorizer()
    matrix = vec.fit_transform(TEXTS)
    return VSMRetriever(vec, matrix, DOC_IDS)


# --- BM25 tests ---

def test_bm25_returns_results():
    r = _build_bm25()
    results = r.retrieve("information retrieval", top_k=3)
    assert len(results) > 0


def test_bm25_rank_order():
    r = _build_bm25()
    results = r.retrieve("information retrieval", top_k=5)
    ranks = [res.rank for res in results]
    assert ranks == sorted(ranks)


def test_bm25_top_result_relevant():
    r = _build_bm25()
    results = r.retrieve("information retrieval", top_k=2)
    top_ids = [res.doc_id for res in results]
    assert "d1" in top_ids or "d3" in top_ids


def test_bm25_param_update():
    r = _build_bm25()
    r1 = r.retrieve("information", top_k=5)
    r.update_params(k1=2.5, b=0.3)
    r2 = r.retrieve("information", top_k=5)
    assert len(r1) > 0 and len(r2) > 0


# --- VSM TF-IDF tests ---

def test_vsm_returns_results():
    r = _build_vsm()
    results = r.retrieve("information retrieval", top_k=3)
    assert len(results) > 0


def test_vsm_scores_between_0_and_1():
    r = _build_vsm()
    results = r.retrieve("machine learning", top_k=5)
    for res in results:
        assert 0.0 <= res.score <= 1.0


def test_vsm_no_results_for_unknown_term():
    r = _build_vsm()
    results = r.retrieve("xyzunknownterm", top_k=5)
    assert len(results) == 0


# --- Fusion tests ---

def test_rrf_merges_results():
    list1 = [RetrievalResult("d1", 0.9, 1), RetrievalResult("d2", 0.7, 2), RetrievalResult("d3", 0.5, 3)]
    list2 = [RetrievalResult("d2", 0.8, 1), RetrievalResult("d3", 0.6, 2), RetrievalResult("d4", 0.4, 3)]
    merged = reciprocal_rank_fusion([list1, list2])
    # d2 and d3 appear in both lists so they should rank high
    top_ids = [r.doc_id for r in merged[:2]]
    assert "d2" in top_ids or "d3" in top_ids


def test_rrf_ranks_are_sequential():
    list1 = [RetrievalResult("d1", 0.9, 1), RetrievalResult("d2", 0.7, 2)]
    list2 = [RetrievalResult("d2", 0.8, 1), RetrievalResult("d3", 0.6, 2)]
    merged = reciprocal_rank_fusion([list1, list2])
    ranks = [r.rank for r in merged]
    assert ranks == list(range(1, len(merged) + 1))


def test_linear_combination():
    list1 = [RetrievalResult("d1", 0.9, 1), RetrievalResult("d2", 0.5, 2)]
    list2 = [RetrievalResult("d1", 0.8, 1), RetrievalResult("d3", 0.6, 2)]
    merged = linear_combination([list1, list2], weights=[0.6, 0.4], top_k=3)
    assert merged[0].doc_id == "d1"  # d1 scores high in both
