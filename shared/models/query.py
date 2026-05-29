from dataclasses import dataclass, field
from typing import Optional
from enum import Enum


class RepresentationModel(str, Enum):
    TFIDF = "tfidf"
    BM25 = "bm25"
    WORD2VEC = "word2vec"
    BERT = "bert"
    HYBRID_SERIAL = "hybrid_serial"
    HYBRID_PARALLEL = "hybrid_parallel"


@dataclass
class Query:
    text: str
    query_id: Optional[str] = None
    dataset: Optional[str] = None
    model: RepresentationModel = RepresentationModel.TFIDF
    top_k: int = 10
    bm25_k1: float = 1.5
    bm25_b: float = 0.75
    use_query_refinement: bool = False
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "text": self.text,
            "query_id": self.query_id,
            "dataset": self.dataset,
            "model": self.model.value,
            "top_k": self.top_k,
            "bm25_k1": self.bm25_k1,
            "bm25_b": self.bm25_b,
            "use_query_refinement": self.use_query_refinement,
        }
