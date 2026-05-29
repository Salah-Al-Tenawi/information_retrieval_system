import sys
sys.path.insert(0, "services/retrieval")

from retrievers.bm25_retriever import BM25Retriever
from retrievers.hybrid.fusion import reciprocal_rank_fusion
from retrievers.base import RetrievalResult


DOCS = [
    ("d1", "information retrieval systems search"),
    ("d2", "machine learning deep neural networks"),
    ("d3", "information systems database management"),
    ("d4", "search engine optimization techniques"),
]


def _build_bm25() -> BM25Retriever:
    tokenized = [text.split() for _, text in DOCS]
    doc_ids = [did for did, _ in DOCS]
    return BM25Retriever(tokenized, doc_ids)


def test_bm25_retrieve():
    retriever = _build_bm25()
    results = retriever.retrieve("information retrieval", top_k=2)
    assert len(results) <= 2
    assert results[0].rank == 1


def test_bm25_params():
    retriever = _build_bm25()
    r1 = retriever.retrieve("information", top_k=4)
    retriever.update_params(k1=2.0, b=0.5)
    r2 = retriever.retrieve("information", top_k=4)
    assert len(r1) > 0 and len(r2) > 0


def test_rrf_fusion():
    list1 = [RetrievalResult("d1", 0.9, 1), RetrievalResult("d2", 0.7, 2)]
    list2 = [RetrievalResult("d2", 0.8, 1), RetrievalResult("d3", 0.6, 2)]
    merged = reciprocal_rank_fusion([list1, list2])
    assert merged[0].doc_id == "d2"  # appears in both lists
