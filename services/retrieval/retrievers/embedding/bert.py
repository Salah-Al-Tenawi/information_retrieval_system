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

    def rerank(self, query: str, candidates: list[RetrievalResult],
               top_k: int = 10) -> list[RetrievalResult]:
        """Re-score a candidate list using BERT similarity (no FAISS search)."""
        if not candidates:
            return []
        q_vec = self.encode(query)
        # Build a map from doc_id to FAISS position
        id_to_pos = {did: i for i, did in enumerate(self._doc_ids)}
        scored = []
        for cand in candidates:
            pos = id_to_pos.get(cand.doc_id)
            if pos is None:
                continue
            # Reconstruct vector from FAISS index
            doc_vec = np.zeros((1, self._index.d), dtype=np.float32)
            self._index.reconstruct(pos, doc_vec[0])
            score = float(np.dot(q_vec, doc_vec[0]))
            scored.append(RetrievalResult(doc_id=cand.doc_id, score=score, rank=0))
        scored.sort(key=lambda x: x.score, reverse=True)
        for i, r in enumerate(scored[:top_k]):
            r.rank = i + 1
        return scored[:top_k]
