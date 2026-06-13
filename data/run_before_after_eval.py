"""
Before/After evaluation: baseline vs with Query Refinement.

Before = retrieval without any query enhancement
After  = retrieval with spell-correction + synonym expansion

Run with services active:
    python data/run_before_after_eval.py --dataset quora
    python data/run_before_after_eval.py --dataset fever
"""
import argparse, json, math, time, sys
from datetime import datetime
from pathlib import Path
import httpx

GATEWAY = "http://localhost:8000"
DATASET = "quora"   # overridden by --dataset
IR_NAMES = {"quora": "beir/quora/test", "fever": "beir/fever/test"}
MODELS  = ["tfidf", "bm25", "bert", "word2vec", "hybrid_serial", "hybrid_parallel"]
MAX_Q   = 50
TOP_K   = 10
OUT     = Path(__file__).parent / "evaluation_before_after.json"


# ── Metric helpers ────────────────────────────────────────────────────────────

def ap(retrieved, relevant):
    if not relevant: return 0.0
    hits = s = 0.0
    for k, d in enumerate(retrieved, 1):
        if d in relevant:
            hits += 1
            s   += hits / k
    return s / len(relevant)

def recall(retrieved, relevant):
    if not relevant: return 0.0
    return len(set(retrieved) & relevant) / len(relevant)

def p_at_k(retrieved, relevant, k=10):
    return sum(1 for d in retrieved[:k] if d in relevant) / k

def ndcg(retrieved, relevant, k=10):
    dcg  = sum(1/math.log2(i+2) for i,d in enumerate(retrieved[:k]) if d in relevant)
    idcg = sum(1/math.log2(i+2) for i in range(min(len(relevant), k)))
    return dcg/idcg if idcg else 0.0


# ── Search ────────────────────────────────────────────────────────────────────

def search(query, model, refine=False):
    body = {
        "query": query, "dataset": DATASET, "model": model,
        "top_k": TOP_K, "use_query_refinement": refine,
        "correct_spelling": True, "expand_synonyms": refine,
    }
    r = httpx.post(f"{GATEWAY}/search/", json=body, timeout=30)
    return [x["doc_id"] for x in r.json().get("results", [])]


# ── Load qrels from ir-datasets ───────────────────────────────────────────────

def load_qrels_and_queries(max_q):
    import ir_datasets
    ds      = ir_datasets.load(IR_NAMES[DATASET])
    qrels   = {}
    for qr in ds.qrels_iter():
        if qr.relevance > 0:
            qrels.setdefault(qr.query_id, set()).add(qr.doc_id)

    queries = {}
    for q in ds.queries_iter():
        if q.query_id in qrels:
            queries[q.query_id] = q.text
        if len(queries) >= max_q:
            break
    return queries, qrels


# ── Evaluate one configuration ────────────────────────────────────────────────

def evaluate(queries, qrels, model, refine, label):
    print(f"\n  [{label}] model={model} refine={refine}")
    maps, recs, ps, ns = [], [], [], []
    for i, (qid, text) in enumerate(queries.items(), 1):
        rel = qrels.get(qid, set())
        try:
            ret = search(text, model, refine)
        except Exception as e:
            print(f"    ERR q{i}: {e}")
            continue
        maps.append(ap(ret, rel))
        recs.append(recall(ret, rel))
        ps.append(p_at_k(ret, rel))
        ns.append(ndcg(ret, rel))
        print(f"    {i}/{len(queries)}", end="\r", flush=True)

    n = len(maps) or 1
    return {
        "MAP":    round(sum(maps)/n, 4),
        "Recall": round(sum(recs)/n, 4),
        "P@10":   round(sum(ps)/n,   4),
        "nDCG":   round(sum(ns)/n,   4),
        "num_queries": n,
    }


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    global DATASET, OUT
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="quora", choices=list(IR_NAMES))
    args = parser.parse_args()
    DATASET = args.dataset
    OUT = Path(__file__).parent / f"evaluation_before_after_{DATASET}.json"

    print(f"Loading {DATASET} test queries + qrels...")
    queries, qrels = load_qrels_and_queries(MAX_Q)
    print(f"Loaded {len(queries)} queries")

    # Load demo dataset into retrieval service if not loaded
    try:
        httpx.post(f"{GATEWAY.replace('8000','8003')}/load/{DATASET}", timeout=300)
    except Exception:
        pass

    report = {
        "generated_at": datetime.now().isoformat(),
        "dataset": DATASET,
        "num_queries": len(queries),
        "before": {},   # no refinement
        "after":  {},   # with query refinement
    }

    for model in MODELS:
        print(f"\n--- {model} ---")
        report["before"][model] = evaluate(queries, qrels, model, refine=False, label="BEFORE")
        report["after"][model]  = evaluate(queries, qrels, model, refine=True,  label="AFTER")

    # ── Print comparison table ────────────────────────────────────────────────
    print("\n\n" + "="*70)
    print(f"  EVALUATION REPORT — Dataset: {DATASET} ({len(queries)} queries)")
    print("="*70)
    print(f"{'Model':<20} {'':6}  {'MAP':>7} {'Recall':>8} {'P@10':>7} {'nDCG':>7}")
    print("-"*70)
    for model in MODELS:
        b = report["before"][model]
        a = report["after"][model]
        print(f"{model:<20} BEFORE   {b['MAP']:>7.4f} {b['Recall']:>8.4f} {b['P@10']:>7.4f} {b['nDCG']:>7.4f}")
        dm  = a['MAP']    - b['MAP']
        dr  = a['Recall'] - b['Recall']
        dp  = a['P@10']   - b['P@10']
        dn  = a['nDCG']   - b['nDCG']
        sign = lambda v: f"+{v:.4f}" if v>=0 else f"{v:.4f}"
        print(f"{'':<20} AFTER    {a['MAP']:>7.4f} {a['Recall']:>8.4f} {a['P@10']:>7.4f} {a['nDCG']:>7.4f}")
        print(f"{'':<20} DELTA    {sign(dm):>7} {sign(dr):>8} {sign(dp):>7} {sign(dn):>7}")
        print("-"*70)

    OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"\nSaved: {OUT}")


if __name__ == "__main__":
    main()
