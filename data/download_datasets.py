"""
Dataset download and indexing script.
Run once before starting services.

Usage:
    python data/download_datasets.py
"""

import ir_datasets
import httpx
import time

GATEWAY_URL = "http://localhost:8000"

DATASETS = {
    "robust04": "disks45/nocr/trec-robust-2004",
    "trec-news": "trec-news/2018",
}


def wait_for_gateway(retries: int = 10) -> bool:
    for _ in range(retries):
        try:
            r = httpx.get(f"{GATEWAY_URL}/health", timeout=3)
            if r.status_code == 200:
                return True
        except Exception:
            pass
        time.sleep(3)
    return False


def index_dataset(name: str, ir_name: str, max_docs: int | None = None) -> None:
    print(f"\n[{name}] Loading from ir-datasets: {ir_name}")
    dataset = ir_datasets.load(ir_name)

    batch_size = 500
    batch = []

    for i, doc in enumerate(dataset.docs_iter()):
        if max_docs and i >= max_docs:
            break
        batch.append({"dataset": name, "doc_id": doc.doc_id, "raw_text": getattr(doc, "text", "") or getattr(doc, "body", "")})

        if len(batch) >= batch_size:
            _send_batch(batch)
            batch = []
            print(f"  indexed {i + 1} docs...", end="\r")

    if batch:
        _send_batch(batch)

    print(f"\n[{name}] Building indexes...")
    httpx.post(f"{GATEWAY_URL}/index/build/{name}", timeout=600)
    print(f"[{name}] Done.")


def _send_batch(docs: list[dict]) -> None:
    for doc in docs:
        httpx.post(f"{GATEWAY_URL}/index/document", json=doc, timeout=10)


if __name__ == "__main__":
    print("Waiting for gateway...")
    if not wait_for_gateway():
        print("Gateway not reachable. Start services first with: docker-compose up")
        exit(1)

    for name, ir_name in DATASETS.items():
        index_dataset(name, ir_name)

    print("\nAll datasets indexed successfully.")
