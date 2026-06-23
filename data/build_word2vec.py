"""
Train Word2Vec on the indexed corpus and save to data/indexes/<dataset>/word2vec.kv
Then add doc vectors as word2vec.vecs.npy + word2vec.ids.pkl

Usage:
    python data/build_word2vec.py --dataset quora
    python data/build_word2vec.py --dataset quora --max-docs 100000
"""
import argparse, gzip, pickle, re, unicodedata
import numpy as np
from pathlib import Path

ROOT       = Path(__file__).parent.parent
INDEXES    = ROOT / "data" / "indexes"
STOPWORDS  = {
    "a","an","the","and","or","but","in","on","at","to","for","of","with",
    "is","are","was","were","be","been","have","has","do","does","did",
    "this","that","it","we","they","he","she","you","i","from","by","not",
}

try:
    from nltk.stem import PorterStemmer as _PS
    _stemmer = _PS()
    def _stem(w: str) -> str: return _stemmer.stem(w)
except Exception:
    def _stem(w: str) -> str: return w


def tokenize(text: str) -> list[str]:
    text = unicodedata.normalize("NFKD", text).lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    tokens = [t for t in text.split() if t not in STOPWORDS and len(t) > 1]
    return [_stem(t) for t in tokens]  # match retrieval pipeline stemming


def build(dataset: str, max_docs: int | None = None) -> None:
    from gensim.models import Word2Vec

    store_path = INDEXES / dataset / "store.pkl"
    if not store_path.exists():
        print(f"ERROR: {store_path} not found")
        return

    print(f"Loading store for {dataset}...")
    with open(store_path, "rb") as f:
        magic = f.read(2)
    opener = gzip.open if magic == b"\x1f\x8b" else open   # support gzip-compressed pickles
    with opener(store_path, "rb") as f:
        store: dict = pickle.load(f)

    doc_ids = list(store.keys())
    if max_docs:
        doc_ids = doc_ids[:max_docs]

    print(f"  Tokenizing {len(doc_ids):,} docs...")
    sentences = []
    for did in doc_ids:
        text = store[did].get("text", "") or store[did].get("title", "")
        tokens = tokenize(text[:512])
        if tokens:
            sentences.append(tokens)

    print(f"  Training Word2Vec (vector_size=100, epochs=5)...")
    model = Word2Vec(
        sentences=sentences,
        vector_size=100,
        window=5,
        min_count=2,
        workers=4,
        epochs=5,
        seed=42,
    )

    out_dir = INDEXES / dataset
    kv_path  = out_dir / "word2vec.kv"
    model.wv.save(str(kv_path))
    print(f"  Saved KeyedVectors: {kv_path}")

    # Pre-compute document vectors
    print(f"  Computing document vectors...")
    wv   = model.wv
    dim  = wv.vector_size
    vecs = []
    ids  = []
    for did in doc_ids:
        text   = store[did].get("text", "") or store[did].get("title", "")
        tokens = [t for t in tokenize(text[:512]) if t in wv]
        if not tokens:
            vec = np.zeros(dim, dtype=np.float32)
        else:
            vec = np.mean([wv[t] for t in tokens], axis=0).astype(np.float32)
            n   = np.linalg.norm(vec)
            if n > 0:
                vec /= n
        vecs.append(vec)
        ids.append(did)

    vecs_arr = np.stack(vecs).astype(np.float32)
    np.save(str(out_dir / "word2vec.vecs.npy"), vecs_arr)
    with open(out_dir / "word2vec.ids.pkl", "wb") as f:
        pickle.dump(ids, f)

    print(f"  Saved vectors: {vecs_arr.shape}")
    print(f"Done — {dataset} Word2Vec ready.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset",  default="quora",
                        choices=["quora","fever","touche","demo"])
    parser.add_argument("--max-docs", type=int, default=None)
    args = parser.parse_args()
    build(args.dataset, args.max_docs)
