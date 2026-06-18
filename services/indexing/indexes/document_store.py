import pickle
from pathlib import Path


class DocumentStore:
    """Stores original document text for display in search results."""

    def __init__(self):
        self._store: dict[str, dict] = {}   # doc_id -> {text, title}

    def add(self, doc_id: str, text: str, title: str = "") -> None:
        self._store[doc_id] = {"text": text, "title": title}

    def add_many(self, docs: list[dict]) -> None:
        """Bulk add. Each doc: {doc_id, text, title}."""
        for d in docs:
            self._store[d["doc_id"]] = {"text": d.get("text", ""), "title": d.get("title", "")}

    def get(self, doc_id: str) -> dict | None:
        return self._store.get(doc_id)

    def get_many(self, doc_ids: list[str]) -> dict[str, dict]:
        return {d: self._store[d] for d in doc_ids if d in self._store}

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
