"""
Fast FAISS index builder — reads from existing store.pkl (no ir-datasets download).
Usage:
    python data/build_vector_index_fast.py --dataset quora
    python data/build_vector_index_fast.py --dataset quora --max-docs 100000
"""
import argparse
import gzip
import pickle
import time
import numpy as np
from pathlib import Path

INDEXES_DIR    = Path(__file__).parent / "indexes"
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
BATCH_SIZE     = 128


def build(dataset: str, max_docs: int | None = None) -> None:
    import faiss
    from sentence_transformers import SentenceTransformer

    store_path = INDEXES_DIR / dataset / "store.pkl"
    if not store_path.exists():
        print(f"ERROR: {store_path} not found. Run indexing first.")
        return

    print(f"\n{'='*55}")
    print(f"  Building FAISS vector index for: {dataset}")
    print(f"{'='*55}")

    # ── Load document store ───────────────────────────────
    print("  Loading document store...", end=" ", flush=True)
    with open(store_path, "rb") as f:
        magic = f.read(2)
    opener = gzip.open if magic == b"\x1f\x8b" else open   # support gzip-compressed pickles
    with opener(store_path, "rb") as f:
        store: dict = pickle.load(f)
    print(f"{len(store):,} documents")

    doc_ids = list(store.keys())
    texts   = [store[d].get("text", "") or store[d].get("title", "") for d in doc_ids]

    if max_docs:
        doc_ids = doc_ids[:max_docs]
        texts   = texts[:max_docs]
        print(f"  Limited to {max_docs:,} documents")

    # Truncate texts
    texts = [t[:512] for t in texts]
    total = len(texts)

    # ── Load model ────────────────────────────────────────
    print(f"  Loading model: {EMBEDDING_MODEL}...")
    model = SentenceTransformer(EMBEDDING_MODEL)
    dim   = model.get_sentence_embedding_dimension()
    print(f"  Embedding dimension: {dim}")

    # ── Encode in batches ─────────────────────────────────
    print(f"  Encoding {total:,} documents (batch={BATCH_SIZE})...")
    t0       = time.time()
    all_vecs = []

    for i in range(0, total, BATCH_SIZE):
        batch = texts[i : i + BATCH_SIZE]
        vecs  = model.encode(batch, normalize_embeddings=True,
                             show_progress_bar=False).astype(np.float32)
        all_vecs.append(vecs)

        done    = min(i + BATCH_SIZE, total)
        elapsed = time.time() - t0
        eta     = (elapsed / done) * (total - done) if done > 0 else 0
        print(f"  {done:>7,}/{total:,}  "
              f"elapsed={elapsed:.0f}s  ETA={eta:.0f}s", end="\r", flush=True)

    print()
    matrix = np.vstack(all_vecs)
    print(f"  Matrix shape: {matrix.shape}  "
          f"({matrix.nbytes / 1e6:.1f} MB)")

    # ── Build FAISS index ─────────────────────────────────
    print("  Building FAISS IndexFlatIP...")
    index = faiss.IndexFlatIP(dim)
    index.add(matrix)
    print(f"  Index contains {index.ntotal:,} vectors")

    # ── Save ──────────────────────────────────────────────
    out_dir = INDEXES_DIR / dataset
    faiss.write_index(index, str(out_dir / "vector.faiss"))
    with open(out_dir / "vector.meta.pkl", "wb") as f:
        pickle.dump({"doc_ids": doc_ids, "dim": dim,
                     "model": EMBEDDING_MODEL, "total": total}, f)

    elapsed = time.time() - t0
    print(f"\n  Saved: {out_dir}/vector.faiss")
    print(f"  Saved: {out_dir}/vector.meta.pkl")
    print(f"  Total time: {elapsed:.0f}s ({elapsed/60:.1f} min)")
    print(f"{'='*55}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset",  default="quora",
                        choices=["quora","fever","touche","demo","test"])
    parser.add_argument("--max-docs", type=int, default=None,
                        help="Limit docs (e.g. 100000 for faster test)")
    args = parser.parse_args()
    build(args.dataset, args.max_docs)
