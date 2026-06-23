"""
Full evaluation pipeline for the IR System.

Loads test queries and qrels from ir-datasets, runs retrieval for every
model × dataset combination, computes MAP / Recall / P@10 / nDCG, and
produces a JSON + markdown report.

Usage:
    # Evaluate all models on all datasets (services must be running)
    python data/run_evaluation.py

    # Evaluate only one dataset
    python data/run_evaluation.py --dataset robust04

    # Limit queries for quick smoke-test
    python data/run_evaluation.py --max-queries 50

    # Save report to a custom path
    python data/run_evaluation.py --output results/eval_report.json
"""

import argparse
import json
import math
import sys
import time
from datetime import datetime
from pathlib import Path

import httpx

GATEWAY_URL = "http://localhost:8000"

DATASETS = {
    "fever": "beir/fever/test",
    "quora": "beir/quora/test",
    "touche": "beir/webis-touche2020/v2",
}

MODELS = ["tfidf", "bm25", "bert", "word2vec", "hybrid_serial", "hybrid_parallel"]

# ─── Metric helpers ──────────────────────────────────────────────────────────

def _ap(retrieved: list[str], relevant: set[str]) -> float:
    """
    Standard Average Precision.
    AP = (1/R) * sum_{k: rel@k=1} Precision@k
    where R = number of relevant documents.
    """
    if not relevant:
        return 0.0
    R = len(relevant)
    hits, total = 0, 0.0
    for i, doc in enumerate(retrieved, 1):
        if doc in relevant:
            hits += 1
            total += hits / i          # Precision@i
    return min(1.0, total / R)         # cap at 1.0 for safety


def _recall(retrieved: list[str], relevant: set[str]) -> float:
    return len(set(retrieved) & relevant) / len(relevant) if relevant else 0.0


def _p_at_k(retrieved: list[str], relevant: set[str], k: int = 10) -> float:
    return len(set(retrieved[:k]) & relevant) / k if k else 0.0


def _dcg(scores: list[float]) -> float:
    """Graded DCG from a list of relevance scores."""
    return sum(s / math.log2(i + 2) for i, s in enumerate(scores))


def _ndcg(retrieved: list[str], relevant: set[str], k: int | None = None) -> float:
    """
    Binary nDCG: relevant=1, non-relevant=0.
    Ideal places all R relevant docs at the top positions.
    """
    top = retrieved[:k] if k else retrieved
    R   = len(relevant)
    if R == 0:
        return 0.0
    actual_scores = [1.0 if d in relevant else 0.0 for d in top]
    # Ideal: R ones followed by zeros
    ideal_scores  = [1.0] * min(R, len(top)) + [0.0] * max(0, len(top) - R)
    ideal = _dcg(ideal_scores)
    return min(1.0, _dcg(actual_scores) / ideal) if ideal > 0 else 0.0


def aggregate(per_query: list[dict]) -> dict:
    n = len(per_query)
    if n == 0:
        return {"MAP": 0.0, "Recall": 0.0, "P@10": 0.0, "nDCG": 0.0, "num_queries": 0}
    return {
        "MAP":        round(sum(q["AP"]     for q in per_query) / n, 4),
        "Recall":     round(sum(q["Recall"] for q in per_query) / n, 4),
        "P@10":       round(sum(q["P@10"]   for q in per_query) / n, 4),
        "nDCG":       round(sum(q["nDCG"]   for q in per_query) / n, 4),
        "num_queries": n,
    }

# ─── IR-datasets loading ──────────────────────────────────────────────────────

def load_queries_and_qrels(ir_name: str, max_queries: int | None = None):
    try:
        import ir_datasets
    except ImportError:
        print("ERROR: ir-datasets not installed. Run: pip install ir-datasets")
        sys.exit(1)

    dataset = ir_datasets.load(ir_name)

    queries: dict[str, str] = {}
    for q in dataset.queries_iter():
        queries[q.query_id] = getattr(q, "text", getattr(q, "title", ""))
        if max_queries and len(queries) >= max_queries:
            break

    qrels: dict[str, set[str]] = {}
    for qrel in dataset.qrels_iter():
        if qrel.query_id not in queries:
            continue
        if qrel.relevance > 0:
            qrels.setdefault(qrel.query_id, set()).add(qrel.doc_id)

    # Keep only queries that have at least one relevant doc
    valid_ids = [qid for qid in queries if qrels.get(qid)]
    print(f"  Loaded {len(valid_ids)} queries with qrels (from {len(queries)} total)")
    return {qid: queries[qid] for qid in valid_ids}, {qid: qrels[qid] for qid in valid_ids}

# ─── Retrieval ────────────────────────────────────────────────────────────────

def retrieve(query: str, dataset: str, model: str, top_k: int = 1000) -> list[str]:
    try:
        resp = httpx.post(
            f"{GATEWAY_URL}/search/",
            json={"query": query, "dataset": dataset, "model": model, "top_k": top_k},
            timeout=30.0,
        )
        if resp.status_code == 200:
            return [r["doc_id"] for r in resp.json().get("results", [])]
        return []
    except Exception:
        return []

# ─── Main evaluation ──────────────────────────────────────────────────────────

def evaluate_model(dataset_name: str, model: str, queries: dict, qrels: dict) -> dict:
    per_query = []
    total = len(queries)
    for i, (qid, qtext) in enumerate(queries.items(), 1):
        retrieved = retrieve(qtext, dataset_name, model, top_k=1000)
        relevant = qrels.get(qid, set())
        per_query.append({
            "query_id": qid,
            "AP":     _ap(retrieved, relevant),
            "Recall": _recall(retrieved, relevant),
            "P@10":   _p_at_k(retrieved, relevant, k=10),
            "nDCG":   _ndcg(retrieved, relevant),
        })
        if i % 10 == 0 or i == total:
            print(f"    [{model}] {i}/{total} queries done", end="\r", flush=True)
    print()
    return aggregate(per_query)


def check_available_models(dataset: str) -> list[str]:
    try:
        resp = httpx.get(f"{GATEWAY_URL}/index/available/{dataset}", timeout=5.0)
        if resp.status_code == 200:
            return resp.json().get("models", [])
    except Exception:
        pass
    return []


def markdown_table(results: dict) -> str:
    lines = ["# Evaluation Report — IR System 2026\n",
             f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n"]
    for dataset, models in results.items():
        lines.append(f"\n## Dataset: {dataset}\n")
        lines.append("| Model | MAP | Recall | P@10 | nDCG | Queries |")
        lines.append("|-------|-----|--------|------|------|---------|")
        for model, metrics in models.items():
            lines.append(
                f"| {model} | {metrics['MAP']} | {metrics['Recall']} | "
                f"{metrics['P@10']} | {metrics['nDCG']} | {metrics['num_queries']} |"
            )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate IR System across all models and datasets")
    parser.add_argument("--dataset", choices=list(DATASETS.keys()), help="Evaluate one dataset only")
    parser.add_argument("--model", choices=MODELS, help="Evaluate one model only")
    parser.add_argument("--max-queries", type=int, default=None, help="Limit number of queries (for testing)")
    parser.add_argument("--top-k", type=int, default=1000, help="Docs to retrieve per query")
    parser.add_argument("--output", default="data/evaluation_report.json", help="Output JSON path")
    args = parser.parse_args()

    # Verify gateway is up
    try:
        httpx.get(f"{GATEWAY_URL}/health", timeout=3).raise_for_status()
    except Exception:
        print("ERROR: Gateway not reachable. Start services first.")
        sys.exit(1)

    targets = {args.dataset: DATASETS[args.dataset]} if args.dataset else DATASETS
    model_targets = [args.model] if args.model else MODELS

    all_results: dict = {}

    for dataset_name, ir_name in targets.items():
        print(f"\n{'='*60}")
        print(f"Evaluating dataset: {dataset_name}")
        print(f"{'='*60}")

        available = check_available_models(dataset_name)
        if not available:
            print(f"  WARNING: No models loaded for {dataset_name}. Run download_datasets.py first.")
            continue

        print(f"  Available models: {available}")
        queries, qrels = load_queries_and_qrels(ir_name, max_queries=args.max_queries)

        if not queries:
            print(f"  WARNING: No valid queries found for {dataset_name}")
            continue

        all_results[dataset_name] = {}

        for model in model_targets:
            if model not in available:
                print(f"  SKIP {model} - not loaded")
                continue
            print(f"\n  Evaluating model: {model}")
            t0 = time.time()
            metrics = evaluate_model(dataset_name, model, queries, qrels)
            elapsed = time.time() - t0
            print(f"    MAP={metrics['MAP']}  Recall={metrics['Recall']}  P@10={metrics['P@10']}  nDCG={metrics['nDCG']}  ({elapsed:.1f}s)")
            all_results[dataset_name][model] = metrics

    # Save JSON report
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    report = {"generated_at": datetime.now().isoformat(), "results": all_results}
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(f"\nJSON report saved -> {out}")

    # Save markdown report
    md_path = out.with_suffix(".md")
    md_path.write_text(markdown_table(all_results), encoding="utf-8")
    print(f"Markdown report saved -> {md_path}")

    # Print summary table
    print("\n" + markdown_table(all_results))


if __name__ == "__main__":
    main()
