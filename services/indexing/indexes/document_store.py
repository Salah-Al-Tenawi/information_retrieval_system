import pickle
from pathlib import Path


class DocumentStore:
    """Stores original document text for display in search results."""

    def __init__(self):
        self._store: dict[str, dict] = {}   # doc_id -> {text, title}

    def add(self, doc_id: str, text: str, title: str = "") -> None:
        self._store[doc_id] = {"text": text, "title": title}

    def get(self, doc_id: str) -> dict | None:
        return self._store.get(doc_id)

    def snippet(self, doc_id: str, max_chars: int = 200) -> str:
        entry = self._store.get(doc_id)
        if not entry:
            return ""
        text = entry.get("text", "")
        return text[:max_chars] + ("..." if len(text) > max_chars else "")

    def title(self, doc_id: str) -> str:
        entry = self._store.get(doc_id)
        if not entry:
            return doc_id
        return entry.get("title") or entry.get("text", "")[:60] + "..."

    def size(self) -> int:
        return len(self._store)

    def save(self, path: Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "wb") as f:
            pickle.dump(self._store, f)

    def load(self, path: Path) -> None:
        with open(path, "rb") as f:
            self._store = pickle.load(f)
