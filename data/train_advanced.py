"""
Train the two *dataset-keyed* advanced features — Topic Detection (LDA) and
Learning-to-Rank (GBR) — and persist a model for EACH dataset, so every
advanced feature works on both Quora and FEVER (not just one).

The other advanced features are dataset-agnostic and need no training:
  - Clustering        : clusters the doc_ids/texts passed in each request
  - Personalization   : builds a per-user profile at request time
  - Multilingual / Distributed / RAG / Agents : reuse the existing indexes

Only Topic Detection and LTR keep a trained model per dataset:
  Topic Detection -> data/indexes/<dataset>/lda.pkl   (persisted by the service)
  LTR             -> data/ltr_models/<dataset>.pkl     (persisted by the service)

LTR features are computed exactly as the LTR service computes them at /rank
time (retrieval_score, doc_length=0.5, query_term_overlap, title_match=0,
position) and candidates come from the SAME gateway /search path the UI uses,
so there is no train/serve skew.

Usage (services must be running — `python run_local.py`):
    python data/train_advanced.py                      # both datasets, both features
    python data/train_advanced.py --dataset quora      # one dataset only
    python data/train_advanced.py --only topics        # one feature only  (topics|ltr)
    python data/train_advanced.py --topic-docs 30000 --ltr-queries 400
"""

import argparse
import os
import pickle
import sys
import time
from pathlib import Path

import httpx

ROOT    = Path(__file__).parent.parent
INDEXES = ROOT / "data" / "indexes"

GATEWAY_URL = os.getenv("GATEWAY_URL", "http://localhost:8000")
TOPIC_URL   = os.getenv("TOPIC_URL",   "http://localhost:8008")
LTR_URL     = os.getenv("LTR_URL",     "http://localhost:8010")

# dataset key -> ir_datasets name (matches data/run_evaluation.py)
DATASETS = {
    "quora": "beir/quora/test",
    "fever": "beir/fever/test",
    "touche": "beir/webis-touche2020/v2",
}


# ─── Topic Detection (LDA) ─────────────────────────────────────────────────────

def _load_store(dataset: str) -> dict | None:
    path = INDEXES / dataset / "store.pkl"
    if not path.exists():
        print(f"  ERROR: {path} not found — index the dataset first "
              f"(python data/fast_index.py --dataset {dataset})")
        return None
    with open(path, "rb") as f:
        return pickle.load(f)


def train_topics(dataset: str, max_docs: int, n_topics: int) -> bool:
    print(f"\n[topics] {dataset}: training LDA ({n_topics} topics)")
    store = _load_store(dataset)
    if not store:
        return False

    doc_ids, texts = [], []
    for did in list(store.keys())[:max_docs]:
        text = (store[did].get("text", "") or store[did].get("title", "")).strip()
        if text:
            doc_ids.append(did)
            texts.append(text[:2000])   # bound payload; LDA only needs term counts

    if len(doc_ids) < n_topics:
        print(f"  WARNING: only {len(doc_ids)} non-empty docs — skipping")
        return False

    print(f"  sending {len(doc_ids):,} docs to {TOPIC_URL}/train ...")
    t0 = time.time()
    try:
        resp = httpx.post(
            f"{TOPIC_URL}/train",
            json={"dataset": dataset, "doc_ids": doc_ids, "texts": texts,
                  "n_topics": n_topics, "max_features": 10000},
            timeout=900.0,
        )
    except Exception as e:
        print(f"  ERROR: topic service unreachable: {e}")
        return False

    if resp.status_code != 200:
        print(f"  ERROR: train failed [{resp.status_code}] {resp.text[:200]}")
        return False

    topics = resp.json().get("topics", [])
    print(f"  OK — trained in {time.time()-t0:.1f}s, persisted lda.pkl")
    for t in topics[:3]:
        print(f"    topic {t['id']}: {', '.join(t['words'][:6])}")
    return True


# ─── Learning to Rank (GBR) ─────────────────────────────────────────────────────

def _load_queries_qrels(ir_name: str, max_queries: int):
    try:
        import ir_datasets
    except ImportError:
        print("  ERROR: ir-datasets not installed. Run: pip install ir-datasets")
        return {}, {}

    ds = ir_datasets.load(ir_name)
    queries = {q.query_id: getattr(q, "text", getattr(q, "title", ""))
               for q in ds.queries_iter()}
    qrels: dict[str, set[str]] = {}
    for qr in ds.qrels_iter():
        if qr.relevance > 0 and qr.query_id in queries:
            qrels.setdefault(qr.query_id, set()).add(qr.doc_id)

    valid = [qid for qid in queries if qrels.get(qid)][:max_queries]
    return {qid: queries[qid] for qid in valid}, {qid: qrels[qid] for qid in valid}


def _search(query: str, dataset: str, top_k: int) -> list[dict]:
    try:
        resp = httpx.post(
            f"{GATEWAY_URL}/search/",
            json={"query": query, "dataset": dataset, "model": "bm25", "top_k": top_k},
            timeout=30.0,
        )
        if resp.status_code == 200:
            return resp.json().get("results", [])
    except Exception:
        pass
    return []


def _features(query: str, result: dict, relevant: set[str]) -> dict:
    """Mirror services/ltr/main.py:_extract_features so train == serve.

    Search results carry only {doc_id, score, rank, snippet}; title and
    doc_length are never supplied at /rank time, so we hold them constant.
    """
    q_terms = set(query.lower().split())
    snippet_terms = set((result.get("snippet") or "").lower().split())
    overlap = len(q_terms & snippet_terms) / max(len(q_terms), 1)
    rank = int(result.get("rank", 1))
    return {
        "query": query,
        "doc_id": result["doc_id"],
        "retrieval_score": float(result.get("score", 0.0)),
        "doc_length": 0.5,                       # inference default (not supplied)
        "query_term_overlap": round(overlap, 4),
        "title_match": 0.0,                      # no title in search results
        "position": round(1.0 / max(rank, 1), 4),
        "relevance": 1 if result["doc_id"] in relevant else 0,
    }


def train_ltr(dataset: str, ir_name: str, max_queries: int,
              top_k: int, neg_ratio: int) -> bool:
    print(f"\n[ltr] {dataset}: building training samples")
    queries, qrels = _load_queries_qrels(ir_name, max_queries)
    if not queries:
        print("  WARNING: no queries with qrels — skipping")
        return False
    print(f"  {len(queries)} queries; retrieving top-{top_k} candidates each ...")

    samples: list[dict] = []
    n_pos = 0
    for i, (qid, qtext) in enumerate(queries.items(), 1):
        results = _search(qtext, dataset, top_k)
        relevant = qrels[qid]
        pos, neg = [], []
        for r in results:
            s = _features(qtext, r, relevant)
            (pos if s["relevance"] else neg).append(s)
        # keep all positives + the hardest (top-ranked) negatives
        neg = neg[:max(len(pos) * neg_ratio, 5)]
        samples.extend(pos + neg)
        n_pos += len(pos)
        if i % 25 == 0 or i == len(queries):
            print(f"    {i}/{len(queries)} queries — {len(samples)} samples "
                  f"({n_pos} positive)", end="\r", flush=True)
    print()

    if len(samples) < 5:
        print(f"  WARNING: only {len(samples)} samples — skipping")
        return False
    if n_pos == 0:
        print("  WARNING: no positive (relevant) candidates retrieved — "
              "model would have no ranking signal; skipping")
        return False

    print(f"  sending {len(samples)} samples to {LTR_URL}/train ...")
    try:
        resp = httpx.post(
            f"{LTR_URL}/train",
            json={"dataset": dataset, "samples": samples},
            timeout=300.0,
        )
    except Exception as e:
        print(f"  ERROR: LTR service unreachable: {e}")
        return False

    if resp.status_code != 200:
        print(f"  ERROR: train failed [{resp.status_code}] {resp.text[:200]}")
        return False

    imp = resp.json().get("feature_importances", {})
    print(f"  OK — persisted {dataset}.pkl")
    for name, val in sorted(imp.items(), key=lambda x: -x[1]):
        print(f"    {name:<20} {val:.3f}")
    return True


# ─── Orchestration ──────────────────────────────────────────────────────────────

def _health(url: str, name: str) -> bool:
    try:
        httpx.get(f"{url}/health", timeout=3.0).raise_for_status()
        return True
    except Exception:
        print(f"ERROR: {name} not reachable at {url} — start services first "
              f"(python run_local.py)")
        return False


def main() -> None:
    ap = argparse.ArgumentParser(description="Train Topic Detection + LTR for each dataset")
    ap.add_argument("--dataset", choices=list(DATASETS), help="One dataset only (default: both)")
    ap.add_argument("--only", choices=["topics", "ltr"], help="Train one feature only")
    ap.add_argument("--topic-docs", type=int, default=20000, help="Docs sampled for LDA")
    ap.add_argument("--n-topics", type=int, default=10, help="Number of LDA topics")
    ap.add_argument("--ltr-queries", type=int, default=300, help="Queries used to build LTR samples")
    ap.add_argument("--ltr-topk", type=int, default=100, help="Candidates retrieved per query")
    ap.add_argument("--neg-ratio", type=int, default=4, help="Negatives per positive, per query")
    args = ap.parse_args()

    do_topics = args.only in (None, "topics")
    do_ltr    = args.only in (None, "ltr")

    # Health checks for only the services we will use
    if do_topics and not _health(TOPIC_URL, "Topic Detection (:8008)"):
        sys.exit(1)
    if do_ltr and (not _health(LTR_URL, "LTR (:8010)") or not _health(GATEWAY_URL, "Gateway (:8000)")):
        sys.exit(1)

    targets = [args.dataset] if args.dataset else list(DATASETS)
    summary: dict[str, dict[str, bool]] = {}

    for ds in targets:
        summary[ds] = {}
        if do_topics:
            summary[ds]["topics"] = train_topics(ds, args.topic_docs, args.n_topics)
        if do_ltr:
            summary[ds]["ltr"] = train_ltr(ds, DATASETS[ds], args.ltr_queries,
                                           args.ltr_topk, args.neg_ratio)

    print(f"\n{'='*50}\nSummary\n{'='*50}")
    for ds, feats in summary.items():
        for feat, ok in feats.items():
            print(f"  {ds:<8} {feat:<8} {'OK' if ok else 'FAILED/SKIPPED'}")

    if all(ok for feats in summary.values() for ok in feats.values()):
        print("\nAll requested models trained for all datasets.")
    else:
        print("\nSome models were not trained — see warnings above.")
        sys.exit(1)


if __name__ == "__main__":
    main()
