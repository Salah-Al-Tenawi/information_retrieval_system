"""
Builds FAISS vector indexes for a dataset using sentence-transformers.
Run AFTER download_datasets.py has indexed the text.

This script reads documents directly from ir-datasets, encodes them
with BERT embeddings, and saves the FAISS index to disk.

Usage:
    python data/build_vector_index.py --dataset robust04
    python data/build_vector_index.py --dataset trec-news --max-docs 50000
"""

import argparse
import pickle
import numpy as np
from pathlib import Path
import sys

DATASETS = {
    "robust04": "disks45/nocr/trec-robust-2004",
    "trec-news": "trec-news/2018",
}

INDEXES_DIR = Path("./data/indexes")
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
BATCH_SIZE = 64


def build_vector_index(name: str, ir_name: str, max_docs: int | None = None) -> None:
    try:
        import ir_datasets
        import faiss
        from sentence_transformers import SentenceTransformer
    except ImportError as e:
        print(f"Missing dependency: {e}. Run: pip install -r requirements.txt")
        sys.exit(1)

    print(f"\nBuilding vector index for: {name}")
    model = SentenceTransformer(EMBEDDING_MODEL)
    dim = model.get_sentence_embedding_dimension()

    dataset = ir_datasets.load(ir_name)
    doc_ids: list[str] = []
    texts: list[str] = []

    print("  Loading documents...")
    for doc in dataset.docs_iter():
        if max_docs and len(doc_ids) >= max_docs:
            break
        text = ""
        for field in ("text", "body", "title"):
            text = getattr(doc, field, "") or ""
            if text:
                break
        if not text.strip():
            continue
        doc_ids.append(doc.doc_id)
        texts.append(text[:512])  # truncate for speed

    print(f"  Encoding {len(texts):,} documents with {EMBEDDING_MODEL}...")
    all_vecs: list[np.ndarray] = []
    for i in range(0, len(texts), BATCH_SIZE):
        batch = texts[i : i + BATCH_SIZE]
        vecs = model.encode(batch, normalize_embeddings=True, show_progress_bar=False)
        all_vecs.append(vecs.astype(np.float32))
        if (i // BATCH_SIZE) % 10 == 0:
            print(f"  {i + len(batch):,}/{len(texts):,}", end="\r", flush=True)

    matrix = np.vstack(all_vecs)
    print(f"\n  Encoded shape: {matrix.shape}")

    print("  Building FAISS IndexFlatIP...")
    index = faiss.IndexFlatIP(dim)
    index.add(matrix)

    out_dir = INDEXES_DIR / name
    out_dir.mkdir(parents=True, exist_ok=True)

    faiss.write_index(index, str(out_dir / "vector.faiss"))
    with open(out_dir / "vector.meta.pkl", "wb") as f:
        pickle.dump({"doc_ids": doc_ids, "dim": dim, "model": EMBEDDING_MODEL}, f)

    print(f"  Saved to {out_dir}/vector.faiss  ({index.ntotal:,} vectors)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build FAISS vector indexes")
    parser.add_argument("--dataset", choices=list(DATASETS.keys()), required=True)
    parser.add_argument("--max-docs", type=int, default=None)
    args = parser.parse_args()

    build_vector_index(args.dataset, DATASETS[args.dataset], max_docs=args.max_docs)
    print("Done.")


if __name__ == "__main__":
    main()
