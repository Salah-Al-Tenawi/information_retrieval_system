"""
Dataset download and full indexing pipeline.

Downloads BEIR datasets from ir-datasets (freely available, no license needed),
preprocesses documents, builds Inverted/TF-IDF/BM25 indexes, and saves to disk.

Chosen datasets:
  - fever  : BEIR FEVER (5.4M Wikipedia docs, has qrels) — satisfies >200K requirement
  - quora  : BEIR Quora  (522K duplicate questions, has qrels)

Usage:
    python data/download_datasets.py                   # both datasets
    python data/download_datasets.py --dataset fever   # one dataset
    python data/download_datasets.py --max-docs 5000   # quick test
"""

import argparse
import time
import sys
import httpx

GATEWAY_URL = "http://localhost:8000"

DATASETS = {
    "fever": "beir/fever/test",    # 5.4M Wikipedia docs, has qrels — satisfies >200K
    "quora": "beir/quora/test",    # 522K duplicate questions, has qrels
}


def wait_for_gateway(retries: int = 15, delay: float = 3.0) -> bool:
    print("Waiting for gateway to be ready...", end="", flush=True)
    for _ in range(retries):
        try:
            r = httpx.get(f"{GATEWAY_URL}/health", timeout=3)
            if r.status_code == 200:
                print(" ready.")
                return True
        except Exception:
            pass
        print(".", end="", flush=True)
        time.sleep(delay)
    print(" FAILED.")
    return False


def index_dataset(name: str, ir_name: str, max_docs: int | None = None) -> None:
    try:
        import ir_datasets
    except ImportError:
        print("ERROR: ir-datasets not installed. Run: pip install ir-datasets")
        sys.exit(1)

    print(f"\n{'='*60}")
    print(f"Dataset: {name}  ({ir_name})")
    print(f"{'='*60}")

    dataset = ir_datasets.load(ir_name)
    batch: list[dict] = []
    batch_size = 200
    total = 0

    for doc in dataset.docs_iter():
        if max_docs and total >= max_docs:
            break

        text = ""
        for field in ("text", "body", "title"):
            text = getattr(doc, field, "") or ""
            if text:
                break

        if not text.strip():
            continue

        batch.append({
            "dataset": name,
            "doc_id": doc.doc_id,
            "raw_text": text[:10_000],  # cap at 10K chars per doc
        })
        total += 1

        if len(batch) >= batch_size:
            _flush_batch(batch)
            batch = []
            print(f"  Indexed {total:,} docs...", end="\r", flush=True)

    if batch:
        _flush_batch(batch)

    print(f"  Indexed {total:,} docs total.")

    print(f"  Building indexes for {name}...")
    try:
        r = httpx.post(f"{GATEWAY_URL}/index/build/{name}", timeout=600)
        if r.status_code == 200:
            print(f"  Indexes built and loaded.")
        else:
            print(f"  WARNING: build returned {r.status_code}: {r.text}")
    except Exception as e:
        print(f"  WARNING: build step failed: {e}")

    print(f"  Done: {name}")


def _flush_batch(docs: list[dict]) -> None:
    with httpx.Client(timeout=15.0) as client:
        for doc in docs:
            try:
                client.post(f"{GATEWAY_URL}/index/document", json=doc)
            except Exception:
                pass


def print_stats(name: str) -> None:
    try:
        r = httpx.get(f"{GATEWAY_URL}/index/stats/{name}", timeout=5)
        if r.status_code == 200:
            data = r.json()
            print(f"  Stats — docs: {data['num_docs']:,}, vocab: {data['vocab_size']:,}")
    except Exception:
        pass


def main() -> None:
    parser = argparse.ArgumentParser(description="Download and index IR datasets")
    parser.add_argument("--dataset", choices=list(DATASETS.keys()), help="Index only this dataset")
    parser.add_argument("--max-docs", type=int, default=None, help="Max docs per dataset (for testing)")
    args = parser.parse_args()

    if not wait_for_gateway():
        print("Gateway not reachable. Start services first:")
        print("  docker-compose up   OR   python run_local.py")
        sys.exit(1)

    targets = {args.dataset: DATASETS[args.dataset]} if args.dataset else DATASETS

    for name, ir_name in targets.items():
        index_dataset(name, ir_name, max_docs=args.max_docs)
        print_stats(name)

    print("\nAll done. Open http://localhost:8501 to start searching.")


if __name__ == "__main__":
    main()
