"""
Fast dataset indexing — preprocesses locally, bulk-adds to indexing service.

Much faster than download_datasets.py (one HTTP call per batch, not per doc).

Usage:
    python data/fast_index.py --dataset quora
    python data/fast_index.py --dataset fever --max-docs 250000
    python data/fast_index.py --dataset quora --batch-size 1000
"""

import argparse
import time
import sys
import re
import unicodedata
from pathlib import Path

import httpx

INDEXING_URL = "http://localhost:8002"
GATEWAY_URL  = "http://localhost:8000"

DATASETS = {
    "fever": "beir/fever/test",
    "quora": "beir/quora/test",
    "touche": "beir/webis-touche2020/v2",   # ~382K docs, natural size (replaces sampled FEVER)
}


# ── Local preprocessing (same logic as Preprocessing Service) ────────────────

def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()

_STOPWORDS = {
    "a","an","the","and","or","but","in","on","at","to","for","of","with",
    "is","are","was","were","be","been","being","have","has","had","do","does",
    "did","will","would","could","should","may","might","shall","can","need",
    "this","that","these","those","it","its","we","they","he","she","you","i",
    "from","by","as","so","if","not","no","nor","yet","both","either","each",
}

try:
    from nltk.stem import PorterStemmer
    _stemmer = PorterStemmer()
    def _stem(token: str) -> str:
        return _stemmer.stem(token)
except Exception:
    def _stem(token: str) -> str:
        return token


def preprocess(text: str) -> str:
    tokens = _normalize(text).split()
    tokens = [t for t in tokens if t not in _STOPWORDS and len(t) > 1]
    return " ".join(_stem(t) for t in tokens)


# ── Helpers ───────────────────────────────────────────────────────────────────

def wait_for_indexing() -> bool:
    for _ in range(10):
        try:
            r = httpx.get(f"{INDEXING_URL}/health", timeout=3)
            if r.status_code == 200:
                return True
        except Exception:
            pass
        time.sleep(2)
    return False


def send_batch(client: httpx.Client, dataset: str, batch: list[dict]) -> bool:
    try:
        r = client.post(
            f"{INDEXING_URL}/add/batch",
            json={"dataset": dataset, "docs": batch},
            timeout=30.0,
        )
        return r.status_code == 200
    except Exception:
        return False


def build_and_load(dataset: str) -> None:
    print(f"\n  Building indexes for {dataset}...")
    try:
        r = httpx.post(f"{GATEWAY_URL}/index/build/{dataset}", timeout=1800)
        data = r.json()
        print(f"  Built: {data.get('num_docs'):,} docs | models: {data.get('loaded_models')}")
        return
    except Exception as e:
        print(f"  Gateway unreachable ({e}) — building via indexing service directly...")
    try:
        r = httpx.post(f"{INDEXING_URL}/build", json={"dataset": dataset}, timeout=1800)
        print(f"  Built: {r.json()}")
        httpx.post(f"{INDEXING_URL}/save", json={"dataset": dataset}, timeout=600)
        print("  Saved to disk.")
    except Exception as e:
        print(f"  Build warning: {e}")


def qrel_doc_ids(dataset) -> set[str]:
    """All doc_ids judged relevant in the test qrels — must be in the index
    or evaluation Recall is artificially zero."""
    ids = set()
    for qr in dataset.qrels_iter():
        if qr.relevance > 0:
            ids.add(qr.doc_id)
    return ids


# ── Main ──────────────────────────────────────────────────────────────────────

def _doc_to_entry(doc) -> dict | None:
    raw = ""
    for field in ("text", "body", "title"):
        raw = getattr(doc, field, "") or ""
        if raw:
            break
    if not raw.strip():
        return None
    processed = preprocess(raw[:2000])   # cap at 2K chars
    title = getattr(doc, "title", "") or raw[:60]
    return {
        "doc_id":   doc.doc_id,
        "text":     processed,
        "raw_text": raw[:500],   # store snippet
        "title":    title[:120],
    }


def index_dataset(name: str, ir_name: str, max_docs: int | None, batch_size: int) -> None:
    try:
        import ir_datasets
    except ImportError:
        print("ERROR: pip install ir-datasets")
        sys.exit(1)

    print(f"\n{'='*60}")
    print(f"Dataset : {name}  ({ir_name})")
    print(f"Batch   : {batch_size} docs/call")
    print(f"{'='*60}")

    dataset = ir_datasets.load(ir_name)
    batch: list[dict] = []
    total, ok, t0 = 0, 0, time.time()

    # Qrel-judged docs go in first: a sampled index without them makes
    # every evaluation metric ~0 regardless of retrieval quality.
    priority_ids = qrel_doc_ids(dataset) if dataset.has_qrels() else set()
    indexed_ids: set[str] = set()

    def flush(client) -> None:
        nonlocal batch, ok
        if batch and send_batch(client, name, batch):
            ok += len(batch)
        batch = []
        elapsed = time.time() - t0
        rate = ok / elapsed if elapsed > 0 else 0
        eta  = (max_docs - ok) / rate if (rate > 0 and max_docs) else 0
        print(
            f"  {ok:>8,} indexed | {rate:,.0f} doc/s"
            + (f" | ETA {eta/60:.1f} min" if eta > 0 else ""),
            end="\r", flush=True,
        )

    with httpx.Client(timeout=30.0) as client:
        if priority_ids:
            print(f"  Indexing {len(priority_ids):,} qrel-judged docs first...")
            store = dataset.docs_store()
            for doc in store.get_many_iter(priority_ids):
                entry = _doc_to_entry(doc)
                if entry is None:
                    continue
                batch.append(entry)
                indexed_ids.add(doc.doc_id)
                total += 1
                if len(batch) >= batch_size:
                    flush(client)
            flush(client)
            print(f"\n  Qrel docs done: {total:,}. Filling to {max_docs or 'all'}...")

        for doc in dataset.docs_iter():
            if max_docs and total >= max_docs:
                break
            if doc.doc_id in indexed_ids:
                continue
            entry = _doc_to_entry(doc)
            if entry is None:
                continue
            batch.append(entry)
            total += 1
            if len(batch) >= batch_size:
                flush(client)
        flush(client)

    elapsed = time.time() - t0
    print(f"\n  Done: {ok:,} docs in {elapsed:.1f}s ({ok/elapsed:,.0f} doc/s)")
    build_and_load(name)


def main() -> None:
    parser = argparse.ArgumentParser(description="Fast bulk dataset indexing")
    parser.add_argument("--dataset",    choices=list(DATASETS), required=True)
    parser.add_argument("--max-docs",   type=int, default=None)
    parser.add_argument("--batch-size", type=int, default=500)
    args = parser.parse_args()

    if not wait_for_indexing():
        print("Indexing service not reachable. Start services first.")
        sys.exit(1)

    index_dataset(args.dataset, DATASETS[args.dataset],
                  max_docs=args.max_docs, batch_size=args.batch_size)
    print("\nDone. Open http://localhost:5173 to search.")


if __name__ == "__main__":
    main()
