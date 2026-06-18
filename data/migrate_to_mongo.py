"""
Load the original document text from each dataset's store.pkl into MongoDB so
the system can read documents back by _id (doc_id) at display time.

Each dataset becomes a collection:  <MONGO_DB>.docs_<dataset>
Document shape:                      {_id: doc_id, text: <original>, title: ...}

Usage:
    python data/migrate_to_mongo.py                    # both quora + fever
    python data/migrate_to_mongo.py --dataset quora
    python data/migrate_to_mongo.py --uri mongodb://localhost:27017 --db ir_system
"""
import argparse
import os
import pickle
from pathlib import Path

ROOT    = Path(__file__).parent.parent
INDEXES = ROOT / "data" / "indexes"
DATASETS = ["quora", "fever"]
BATCH = 5000


def migrate(dataset: str, uri: str, db_name: str) -> bool:
    from pymongo import MongoClient, ReplaceOne

    store_path = INDEXES / dataset / "store.pkl"
    if not store_path.exists():
        print(f"  [{dataset}] store.pkl not found at {store_path} — skipping")
        return False

    print(f"  [{dataset}] loading store.pkl ...")
    with open(store_path, "rb") as f:
        store: dict = pickle.load(f)

    client = MongoClient(uri, serverSelectionTimeoutMS=5000)
    client.admin.command("ping")
    col = client[db_name][f"docs_{dataset}"]

    total = len(store)
    print(f"  [{dataset}] upserting {total:,} docs into {db_name}.docs_{dataset} ...")
    ops, done = [], 0
    for doc_id, entry in store.items():
        ops.append(ReplaceOne(
            {"_id": doc_id},
            {"_id": doc_id,
             "text":  entry.get("text", ""),
             "title": entry.get("title", "")},
            upsert=True,
        ))
        if len(ops) >= BATCH:
            col.bulk_write(ops, ordered=False)
            done += len(ops); ops = []
            print(f"    {done:,}/{total:,}", end="\r", flush=True)
    if ops:
        col.bulk_write(ops, ordered=False)
        done += len(ops)
    print(f"    {done:,}/{total:,}")

    count = col.estimated_document_count()
    print(f"  [{dataset}] done — collection now holds ~{count:,} docs")
    return True


def main() -> None:
    ap = argparse.ArgumentParser(description="Migrate store.pkl document text into MongoDB")
    ap.add_argument("--dataset", choices=DATASETS, help="One dataset only (default: both)")
    ap.add_argument("--uri", default=os.getenv("MONGO_URI", "mongodb://localhost:27017"))
    ap.add_argument("--db",  default=os.getenv("MONGO_DB", "ir_system"))
    args = ap.parse_args()

    try:
        from pymongo import MongoClient
        MongoClient(args.uri, serverSelectionTimeoutMS=5000).admin.command("ping")
    except Exception as e:
        print(f"ERROR: cannot reach MongoDB at {args.uri}\n  {e}")
        print("Start one first, e.g.:  docker run -d -p 27017:27017 --name ir-mongo mongo:7")
        raise SystemExit(1)

    targets = [args.dataset] if args.dataset else DATASETS
    ok = all(migrate(ds, args.uri, args.db) for ds in targets)
    print("\nMigration complete." if ok else "\nMigration finished with skips — see above.")


if __name__ == "__main__":
    main()
