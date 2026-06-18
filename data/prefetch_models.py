"""
Pre-download every model and NLTK resource the system loads at runtime, so the
whole stack runs OFFLINE (e.g. a lecture hall with no internet). Run this once
while online; afterwards every service finds its assets in the local cache.

Caches populated:
  - HuggingFace models (~/.cache/huggingface): BERT retrieval, multilingual
    sentence-transformer, RAG generator (flan-t5-small)
  - NLTK data: stopwords, punkt, punkt_tab, wordnet, omw-1.4

Usage:
    python data/prefetch_models.py
"""
import sys

HF_MODELS = {
    "BERT retrieval":   "sentence-transformers/all-MiniLM-L6-v2",
    "Multilingual":     "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
}
RAG_MODEL = "google/flan-t5-small"
NLTK_RESOURCES = ["stopwords", "punkt", "punkt_tab", "wordnet", "omw-1.4"]


def fetch_sentence_transformers() -> bool:
    ok = True
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError:
        print("  SKIP sentence-transformers not installed")
        return False
    for label, name in HF_MODELS.items():
        try:
            print(f"  [{label}] {name} ...", flush=True)
            SentenceTransformer(name)   # downloads + caches on first call
            print(f"    OK")
        except Exception as e:
            print(f"    FAILED: {e}")
            ok = False
    return ok


def fetch_rag_generator() -> bool:
    try:
        from transformers import pipeline
        print(f"  [RAG] {RAG_MODEL} ...", flush=True)
        pipeline("text2text-generation", model=RAG_MODEL)
        print("    OK")
        return True
    except Exception as e:
        print(f"    FAILED: {e}")
        return False


def fetch_nltk() -> bool:
    try:
        import nltk
    except ImportError:
        print("  SKIP nltk not installed")
        return False
    ok = True
    for res in NLTK_RESOURCES:
        try:
            nltk.download(res, quiet=True)
            print(f"  nltk:{res} OK")
        except Exception as e:
            print(f"  nltk:{res} FAILED: {e}")
            ok = False
    return ok


def main() -> None:
    print("Prefetching HuggingFace sentence-transformers ...")
    a = fetch_sentence_transformers()
    print("Prefetching RAG generator ...")
    b = fetch_rag_generator()
    print("Prefetching NLTK data ...")
    c = fetch_nltk()

    print("\nDone." if (a and b and c) else "\nFinished with some failures — see above.")
    sys.exit(0 if (a and b and c) else 1)


if __name__ == "__main__":
    main()
