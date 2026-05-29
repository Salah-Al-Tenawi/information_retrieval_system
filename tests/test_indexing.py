import pickle
import tempfile
from pathlib import Path

from indexes.inverted_index import InvertedIndex
from indexes.tfidf_index import TFIDFIndex
from indexes.bm25_index import BM25Index


DOCS = [
    ("d1", "information retrieval systems search"),
    ("d2", "machine learning deep neural networks"),
    ("d3", "information systems database management"),
]


# --- InvertedIndex ---

def test_inverted_index_add_and_size():
    idx = InvertedIndex()
    for doc_id, text in DOCS:
        idx.add(doc_id, text)
    assert idx.size() == 3


def test_inverted_index_postings():
    idx = InvertedIndex()
    for doc_id, text in DOCS:
        idx.add(doc_id, text)
    postings = idx.get_postings("information")
    assert len(postings) == 2  # d1 and d3


def test_inverted_index_unknown_term():
    idx = InvertedIndex()
    for doc_id, text in DOCS:
        idx.add(doc_id, text)
    assert idx.get_postings("unknownxyz") == []


def test_inverted_index_save_load(tmp_path):
    idx = InvertedIndex()
    for doc_id, text in DOCS:
        idx.add(doc_id, text)
    p = tmp_path / "inv.pkl"
    idx.save(p)
    idx2 = InvertedIndex()
    idx2.load(p)
    assert idx2.size() == 3
    assert len(idx2.get_postings("information")) == 2


# --- TFIDFIndex ---

def test_tfidf_build():
    idx = TFIDFIndex()
    for doc_id, text in DOCS:
        idx.add(doc_id, text)
    idx.build()
    assert idx.get_matrix().shape[0] == 3


def test_tfidf_save_load(tmp_path):
    idx = TFIDFIndex()
    for doc_id, text in DOCS:
        idx.add(doc_id, text)
    idx.build()
    p = tmp_path / "tfidf"
    idx.save(p)
    idx2 = TFIDFIndex()
    idx2.load(p)
    assert idx2.size() == 3


# --- BM25Index ---

def test_bm25_build_and_scores():
    idx = BM25Index()
    for doc_id, text in DOCS:
        idx.add(doc_id, text)
    idx.build()
    scores = idx.get_scores(["information", "retrieval"])
    assert len(scores) == 3
    assert scores[0] > scores[1]  # d1 more relevant than d2


def test_bm25_rebuild_changes_scores():
    idx = BM25Index(k1=1.5, b=0.75)
    for doc_id, text in DOCS:
        idx.add(doc_id, text)
    idx.build()
    s1 = idx.get_scores(["information"])
    idx.rebuild(k1=0.5, b=0.1)
    s2 = idx.get_scores(["information"])
    assert s1 != s2


def test_bm25_save_load(tmp_path):
    idx = BM25Index()
    for doc_id, text in DOCS:
        idx.add(doc_id, text)
    idx.build()
    p = tmp_path / "bm25.pkl"
    idx.save(p)
    idx2 = BM25Index()
    idx2.load(p)
    assert idx2.size() == 3
