from abc import ABC, abstractmethod
from pathlib import Path


class BaseIndex(ABC):
    @abstractmethod
    def add(self, doc_id: str, text: str) -> None:
        ...

    @abstractmethod
    def build(self) -> None:
        ...

    @abstractmethod
    def save(self, path: Path) -> None:
        ...

    @abstractmethod
    def load(self, path: Path) -> None:
        ...

    @abstractmethod
    def size(self) -> int:
        ...
