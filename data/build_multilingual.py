"""
Build the Multilingual retrieval index (FAISS) for a dataset, OFFLINE, from the
already-indexed document store. Encodes every document with the multilingual
sentence-transformer and saves `multilingual.faiss` + `multilingual.meta.pkl`,
so the Multilingual service works on this dataset. One index per dataset — the
feature must work on every dataset.

Run once per dataset (heavy on CPU for large corpora):
    python data/build_multilingual.py --dataset quora
"""
import argparse
import gzip
import os
import pickle
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
INDEXES = ROOT / "data" / "indexes"
MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


def _load_pickle(path):
    """Load a (possibly gzip-compressed) pickle — matches the index I/O format."""
    with open(path, "rb") as f:
        magic = f.read(2)
    opener = gzip.open if magic == b"\x1f\x8b" else open
    with opener(path, "rb") as f:
        return pickle.load(f)


def build(dataset: str, batch_size: int, limit: int | None) -> None:
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
    import faiss
    from sentence_transformers import SentenceTransformer

    base = INDEXES / dataset
    store = _load_pickle(base / "store.pkl")          # {doc_id: {text, title}}
    doc_ids = list(store.keys())
    if limit:
        doc_ids = doc_ids[:limit]
    texts = [(store[d].get("title", "") + " " + store[d].get("text", "")).strip() for d in doc_ids]
    print(f"[{dataset}] encoding {len(doc_ids):,} docs with {MODEL_NAME}")

    model = SentenceTransformer(MODEL_NAME)
    dim = model.get_sentence_embedding_dimension()
    t0 = time.time()
    vecs = model.encode(texts, normalize_embeddings=True, batch_size=batch_size,
                        show_progress_bar=True).astype(np.float32)
    print(f"  encoded in {time.time() - t0:.0f}s")

    index = faiss.IndexFlatIP(dim)
    index.add(vecs)
    faiss.write_index(index, str(base / "multilingual.faiss"))
    # Plain pickle meta — matches the Multilingual service's /load reader.
    with open(base / "multilingual.meta.pkl", "wb") as f:
        pickle.dump({"doc_ids": doc_ids, "dim": dim}, f)
    print(f"  saved {base / 'multilingual.faiss'} ({len(doc_ids):,} docs)")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True)
    ap.add_argument("--batch-size", type=int, default=64)
    ap.add_argument("--limit", type=int, default=None, help="cap #docs (testing)")
    args = ap.parse_args()
    build(args.dataset, args.batch_size, args.limit)


if __name__ == "__main__":
    main()
