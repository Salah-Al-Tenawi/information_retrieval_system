"""
Build a fast `bm25s` index for a dataset from its existing bm25.pkl
(tokenised docs). Queries against the saved index take ~0.05s even on 380K+
docs — vs ~35s for the pure-Python rank_bm25 loop on a large corpus.

Usage:
    python data/build_bm25s.py --dataset touche
    python data/build_bm25s.py --dataset quora
"""
import argparse
import gzip
import pickle
import time
from pathlib import Path

import bm25s

INDEXES = Path(__file__).parent / "indexes"


def _load_pickle(path: Path):
    with open(path, "rb") as f:
        magic = f.read(2)
    opener = gzip.open if magic == b"\x1f\x8b" else open   # support gzip-compressed pickles
    with opener(path, "rb") as f:
        return pickle.load(f)


def build(dataset: str) -> None:
    base = INDEXES / dataset
    src = base / "bm25.pkl"
    if not src.exists():
        print(f"ERROR: {src} not found. Run indexing first.")
        return

    data = _load_pickle(src)
    toks = data["tokenized_docs"]
    k1, b = data.get("k1", 1.5), data.get("b", 0.75)
    print(f"[{dataset}] building bm25s index over {len(toks):,} docs (k1={k1}, b={b}) ...")

    t0 = time.time()
    bm = bm25s.BM25(k1=k1, b=b)
    bm.index(toks)
    out = base / "bm25s_index"
    bm.save(str(out))
    print(f"  saved {out}  ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True)
    args = ap.parse_args()
    build(args.dataset)
