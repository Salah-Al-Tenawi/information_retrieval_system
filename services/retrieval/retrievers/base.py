from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class RetrievalResult:
    doc_id: str
    score: float
    rank: int
    snippet: Optional[str] = None

    def to_dict(self) -> dict:
        return {"doc_id": self.doc_id, "score": round(self.score, 6), "rank": self.rank, "snippet": self.snippet}


class BaseRetriever(ABC):
    @abstractmethod
    def retrieve(self, query: str, top_k: int = 10) -> list[RetrievalResult]:
        ...
