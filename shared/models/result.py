from dataclasses import dataclass, field
from typing import Optional


@dataclass
class RetrievalResult:
    doc_id: str
    score: float
    rank: int
    title: Optional[str] = None
    snippet: Optional[str] = None
    dataset: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "doc_id": self.doc_id,
            "score": round(self.score, 6),
            "rank": self.rank,
            "title": self.title,
            "snippet": self.snippet,
            "dataset": self.dataset,
        }


@dataclass
class EvaluationReport:
    model: str
    dataset: str
    map_score: float
    recall: float
    precision_at_10: float
    ndcg: float
    num_queries: int
    details: list = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "model": self.model,
            "dataset": self.dataset,
            "MAP": round(self.map_score, 4),
            "Recall": round(self.recall, 4),
            "P@10": round(self.precision_at_10, 4),
            "nDCG": round(self.ndcg, 4),
            "num_queries": self.num_queries,
        }
