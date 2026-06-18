"""MongoDB-backed document store.

Drop-in replacement for ``DocumentStore`` with the same interface, used so the
ORIGINAL (un-cleaned) document text lives in a database and is read back by
``_id`` (the doc_id) when displaying the top-K results — fast point lookups
instead of holding the whole corpus in a pickle file.

One collection per dataset:  <MONGO_DB>.docs_<dataset>
Document shape:              {_id: doc_id, text: <original raw text>, title: ...}
"""
import os
from pathlib import Path


class MongoDocumentStore:
    """Same interface as ``DocumentStore`` (add/get/snippet/title/size/save/load)
    plus batched ``add_many``/``get_many`` for efficient bulk writes and the
    top-K read-by-ID lookup."""

    def __init__(self, dataset: str, uri: str | None = None, db_name: str | None = None):
        from pymongo import MongoClient

        uri = uri or os.getenv("MONGO_URI", "mongodb://localhost:27017")
        db_name = db_name or os.getenv("MONGO_DB", "ir_system")
        self._dataset = dataset
        # serverSelectionTimeoutMS keeps a dead server from hanging the service
        self._client = MongoClient(uri, serverSelectionTimeoutMS=3000)
        self._client.admin.command("ping")          # raises if unreachable
        self._col = self._client[db_name][f"docs_{dataset}"]

    # ── writes ────────────────────────────────────────────────────────────────

    def add(self, doc_id: str, text: str, title: str = "") -> None:
        self._col.replace_one(
            {"_id": doc_id},
            {"_id": doc_id, "text": text, "title": title},
            upsert=True,
        )

    def add_many(self, docs: list[dict]) -> None:
        """Bulk upsert. Each doc: {doc_id, text, title}."""
        from pymongo import ReplaceOne

        ops = [
            ReplaceOne(
                {"_id": d["doc_id"]},
                {"_id": d["doc_id"], "text": d.get("text", ""), "title": d.get("title", "")},
                upsert=True,
            )
            for d in docs
        ]
        if ops:
            self._col.bulk_write(ops, ordered=False)

    # ── reads ─────────────────────────────────────────────────────────────────

    def get(self, doc_id: str) -> dict | None:
        d = self._col.find_one({"_id": doc_id})
        if not d:
            return None
        return {"text": d.get("text", ""), "title": d.get("title", "")}

    def get_many(self, doc_ids: list[str]) -> dict[str, dict]:
        """Single round-trip read-by-ID for a list of doc_ids (the top-K path)."""
        cursor = self._col.find({"_id": {"$in": list(doc_ids)}})
        return {
            d["_id"]: {"text": d.get("text", ""), "title": d.get("title", "")}
            for d in cursor
        }

    def snippet(self, doc_id: str, max_chars: int = 200) -> str:
        entry = self.get(doc_id)
        if not entry:
            return ""
        text = entry.get("text", "")
        return text[:max_chars] + ("..." if len(text) > max_chars else "")

    def title(self, doc_id: str) -> str:
        entry = self.get(doc_id)
        if not entry:
            return doc_id
        return entry.get("title") or entry.get("text", "")[:60] + "..."

    def size(self) -> int:
        return self._col.estimated_document_count()

    # ── persistence no-ops (data already lives in MongoDB) ──────────────────────

    def save(self, path: Path | None = None) -> None:
        """No-op: documents are already persisted in MongoDB."""

    def load(self, path: Path | None = None) -> None:
        """No-op: documents are read live from MongoDB."""
