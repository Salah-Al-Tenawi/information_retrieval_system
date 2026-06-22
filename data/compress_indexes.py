"""
Gzip-compress the persisted pickle index files in-place (project requirement:
models/indexes are stored COMPRESSED). Safe to run repeatedly — files already
gzipped are skipped. Loaders auto-detect the gzip header, so nothing breaks.

Only the pickle files whose readers auto-detect gzip are compressed. `lda.pkl`
is intentionally excluded (the topic-detection service on `main` still reads it
with plain pickle). `.npz` (already compressed by scipy), `.npy`, `.faiss` and
gensim `.kv` are left untouched.

Usage:
    python data/compress_indexes.py                 # all datasets
    python data/compress_indexes.py --dataset quora
"""
import argparse
import gzip
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEXES = ROOT / "data" / "indexes"

# Pickle files whose loaders auto-detect gzip (indexing + retrieval services).
SAFE_FILES = {
    "store.pkl", "inverted.pkl", "bm25.pkl",
    "tfidf.meta.pkl", "word2vec.ids.pkl", "vector.meta.pkl",
}


def _is_gzip(path: Path) -> bool:
    with open(path, "rb") as f:
        return f.read(2) == b"\x1f\x8b"


def compress_dataset(ds_dir: Path) -> None:
    print(f"\n[{ds_dir.name}]")
    for name in sorted(SAFE_FILES):
        p = ds_dir / name
        if not p.exists():
            continue
        if _is_gzip(p):
            print(f"  skip  {name} (already compressed)")
            continue
        before = p.stat().st_size
        data = p.read_bytes()
        with gzip.open(p, "wb", compresslevel=6) as f:
            f.write(data)
        after = p.stat().st_size
        print(f"  gzip  {name}: {before/1e6:.1f}MB -> {after/1e6:.1f}MB "
              f"({100*(1-after/before):.0f}% smaller)")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", help="single dataset (default: all)")
    args = ap.parse_args()

    if args.dataset:
        dirs = [INDEXES / args.dataset]
    else:
        dirs = [d for d in INDEXES.iterdir() if d.is_dir()]

    for d in dirs:
        if d.exists():
            compress_dataset(d)
    print("\nDone.")


if __name__ == "__main__":
    main()
