from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Document:
    doc_id: str
    text: str
    title: Optional[str] = None
    dataset: Optional[str] = None
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "doc_id": self.doc_id,
            "text": self.text,
            "title": self.title,
            "dataset": self.dataset,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Document":
        return cls(
            doc_id=data["doc_id"],
            text=data["text"],
            title=data.get("title"),
            dataset=data.get("dataset"),
            metadata=data.get("metadata", {}),
        )
