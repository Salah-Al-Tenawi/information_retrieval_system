from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from scipy.sparse import save_npz, load_npz
import numpy as np
from .base import BaseIndex
from ._io import save_pickle, load_pickle


class TFIDFIndex(BaseIndex):
    """Builds and stores a TF-IDF matrix using scikit-learn."""

    def __init__(self, max_features: int = 100_000):
        self._vectorizer = TfidfVectorizer(max_features=max_features)
        self._matrix = None
        self._doc_ids: list[str] = []
        self._texts: list[str] = []

    def add(self, doc_id: str, text: str) -> None:
        self._doc_ids.append(doc_id)
        self._texts.append(text)

    def build(self) -> None:
        self._matrix = self._vectorizer.fit_transform(self._texts)

    def get_matrix(self):
        return self._matrix

    def get_vectorizer(self) -> TfidfVectorizer:
        return self._vectorizer

    def get_doc_ids(self) -> list[str]:
        return self._doc_ids

    def size(self) -> int:
        return len(self._doc_ids)

    def save(self, path: Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        save_npz(str(path) + ".matrix.npz", self._matrix)
        save_pickle({"vectorizer": self._vectorizer, "doc_ids": self._doc_ids}, str(path) + ".meta.pkl")

    def load(self, path: Path) -> None:
        self._matrix = load_npz(str(path) + ".matrix.npz")
        data = load_pickle(str(path) + ".meta.pkl")
        self._vectorizer = data["vectorizer"]
        self._doc_ids = data["doc_ids"]
