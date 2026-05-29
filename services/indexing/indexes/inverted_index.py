import pickle
from collections import defaultdict
from pathlib import Path
from .base import BaseIndex


class InvertedIndex(BaseIndex):
    """Maps each term to the list of (doc_id, term_frequency) pairs."""

    def __init__(self):
        self._index: dict[str, list[tuple[str, int]]] = defaultdict(list)
        self._doc_ids: list[str] = []
        self._doc_lengths: dict[str, int] = {}

    def add(self, doc_id: str, text: str) -> None:
        tokens = text.split()
        self._doc_ids.append(doc_id)
        self._doc_lengths[doc_id] = len(tokens)
        freq: dict[str, int] = defaultdict(int)
        for token in tokens:
            freq[token] += 1
        for term, tf in freq.items():
            self._index[term].append((doc_id, tf))

    def build(self) -> None:
        pass  # already built incrementally

    def get_postings(self, term: str) -> list[tuple[str, int]]:
        return self._index.get(term, [])

    def vocab_size(self) -> int:
        return len(self._index)

    def size(self) -> int:
        return len(self._doc_ids)

    def save(self, path: Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "wb") as f:
            pickle.dump({"index": dict(self._index), "doc_ids": self._doc_ids, "lengths": self._doc_lengths}, f)

    def load(self, path: Path) -> None:
        with open(path, "rb") as f:
            data = pickle.load(f)
        self._index = defaultdict(list, data["index"])
        self._doc_ids = data["doc_ids"]
        self._doc_lengths = data["lengths"]
