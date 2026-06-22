from pathlib import Path
from rank_bm25 import BM25Okapi
from .base import BaseIndex
from ._io import save_pickle, load_pickle


class BM25Index(BaseIndex):
    """BM25 index with configurable k1 and b parameters."""

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self._doc_ids: list[str] = []
        self._tokenized_docs: list[list[str]] = []
        self._bm25: BM25Okapi | None = None

    def add(self, doc_id: str, text: str) -> None:
        self._doc_ids.append(doc_id)
        self._tokenized_docs.append(text.split())

    def build(self) -> None:
        self._bm25 = BM25Okapi(self._tokenized_docs, k1=self.k1, b=self.b)

    def rebuild(self, k1: float, b: float) -> None:
        self.k1 = k1
        self.b = b
        self._bm25 = BM25Okapi(self._tokenized_docs, k1=k1, b=b)

    def get_scores(self, query_tokens: list[str]) -> list[float]:
        if self._bm25 is None:
            raise RuntimeError("BM25 index not built. Call build() first.")
        return self._bm25.get_scores(query_tokens).tolist()

    def get_doc_ids(self) -> list[str]:
        return self._doc_ids

    def size(self) -> int:
        return len(self._doc_ids)

    def save(self, path: Path) -> None:
        save_pickle({
            "doc_ids": self._doc_ids,
            "tokenized_docs": self._tokenized_docs,
            "k1": self.k1,
            "b": self.b,
        }, path)

    def load(self, path: Path) -> None:
        data = load_pickle(path)
        self._doc_ids = data["doc_ids"]
        self._tokenized_docs = data["tokenized_docs"]
        self.k1 = data["k1"]
        self.b = data["b"]
        self.build()
