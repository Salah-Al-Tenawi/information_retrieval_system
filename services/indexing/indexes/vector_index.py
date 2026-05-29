import pickle
import numpy as np
import faiss
from pathlib import Path
from .base import BaseIndex


class VectorIndex(BaseIndex):
    """FAISS-based vector index for dense embedding search."""

    def __init__(self, dim: int = 384):
        self.dim = dim
        self._doc_ids: list[str] = []
        self._vectors: list[np.ndarray] = []
        self._index: faiss.Index | None = None

    def add(self, doc_id: str, text: str) -> None:
        raise NotImplementedError("Use add_vector() for VectorIndex.")

    def add_vector(self, doc_id: str, vector: np.ndarray) -> None:
        self._doc_ids.append(doc_id)
        self._vectors.append(vector.astype(np.float32))

    def build(self) -> None:
        matrix = np.stack(self._vectors)
        faiss.normalize_L2(matrix)
        self._index = faiss.IndexFlatIP(self.dim)  # inner product = cosine after normalization
        self._index.add(matrix)

    def search(self, query_vector: np.ndarray, top_k: int = 10) -> list[tuple[str, float]]:
        q = query_vector.astype(np.float32).reshape(1, -1)
        faiss.normalize_L2(q)
        scores, indices = self._index.search(q, top_k)
        return [(self._doc_ids[i], float(scores[0][r])) for r, i in enumerate(indices[0]) if i != -1]

    def get_doc_ids(self) -> list[str]:
        return self._doc_ids

    def size(self) -> int:
        return len(self._doc_ids)

    def save(self, path: Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self._index, str(path) + ".faiss")
        with open(str(path) + ".meta.pkl", "wb") as f:
            pickle.dump({"doc_ids": self._doc_ids, "dim": self.dim}, f)

    def load(self, path: Path) -> None:
        self._index = faiss.read_index(str(path) + ".faiss")
        with open(str(path) + ".meta.pkl", "rb") as f:
            data = pickle.load(f)
        self._doc_ids = data["doc_ids"]
        self.dim = data["dim"]
