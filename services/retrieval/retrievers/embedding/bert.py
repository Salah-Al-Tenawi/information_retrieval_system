import numpy as np
import faiss
from sentence_transformers import SentenceTransformer
from ..base import BaseRetriever, RetrievalResult


class BERTRetriever(BaseRetriever):
    """Dense retrieval using sentence-transformers + FAISS."""

    def __init__(self, model_name: str, faiss_index: faiss.Index, doc_ids: list[str]):
        self._model = SentenceTransformer(model_name)
        self._index = faiss_index
        self._doc_ids = doc_ids

    def encode(self, text: str) -> np.ndarray:
        return self._model.encode(text, normalize_embeddings=True).astype(np.float32)

    def retrieve(self, query: str, top_k: int = 10) -> list[RetrievalResult]:
        q_vec = self.encode(query).reshape(1, -1)
        scores, indices = self._index.search(q_vec, top_k)
        return [
            RetrievalResult(doc_id=self._doc_ids[i], score=float(scores[0][r]), rank=r + 1)
            for r, i in enumerate(indices[0])
            if i != -1
        ]
