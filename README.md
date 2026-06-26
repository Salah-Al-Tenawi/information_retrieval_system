# Information Retrieval System 2026

A full-featured Information Retrieval engine built with **Service-Oriented Architecture (SOA)** using Python and FastAPI.
It supports six retrieval models — TF-IDF, BM25, BERT embeddings, Word2Vec, and two Hybrid models (Serial / Parallel) —
plus three advanced features (**RAG, Documents Clustering, Learning-to-Rank**), evaluated on two complete benchmark
datasets: **Quora (522K docs)** and **Touché-2020 (382K docs)**.

---

## Architecture Diagram

```mermaid
graph TB
    classDef user     fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a,font-weight:bold
    classDef frontend fill:#ede9fe,stroke:#7c3aed,color:#4c1d95,font-weight:bold
    classDef gateway  fill:#fef3c7,stroke:#d97706,color:#78350f,font-weight:bold
    classDef core     fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef extra    fill:#cffafe,stroke:#0891b2,color:#164e63
    classDef storage  fill:#fce7f3,stroke:#db2777,color:#831843

    USER(["User"]):::user
    FE["Frontend\nReact · Vite · Tailwind\n:5173"]:::frontend
    GW["API Gateway\nFastAPI\n:8000"]:::gateway

    subgraph CORE["Core Services"]
        PP["Preprocessing\n:8001\nNormalize·Stopwords·Stem"]:::core
        IDX["Indexing\n:8002\nInverted·TF-IDF·BM25·FAISS"]:::core
        RET["Retrieval\n:8003\nTF-IDF·BM25·BERT·Word2Vec\nHybrid Serial/Parallel"]:::core
        RNK["Ranking & Eval\n:8004\nMAP·Recall·P@10·nDCG"]:::core
        QR["Query Refinement\n:8005\nSpell·Synonyms·Suggest"]:::core
    end

    subgraph EXTRA["Advanced Features"]
        CLU["Clustering\n:8006\nK-Means + silhouette"]:::extra
        LTR["LTR\n:8010\nGradientBoosting"]:::extra
        RAG["RAG\n:8013\nflan-t5-small"]:::extra
    end

    subgraph STORE["Persistent Storage"]
        FIDX[("Indexes\ndata/indexes/\nbm25·tfidf·faiss·word2vec")]:::storage
        DOCS[("Document Store\nMongoDB · docs_<dataset>")]:::storage
    end

    USER -->|HTTP| FE
    FE   -->|REST JSON| GW
    GW --> PP & IDX & RET & RNK & QR
    GW --> CLU & LTR & RAG
    IDX <-->|read/write| FIDX & DOCS
    RET -->|read| FIDX
    RAG -->|retrieve| RET
```

---

## Services

### Core Services

| Service | Port | Responsibility |
|---------|------|----------------|
| **API Gateway** | 8000 | Central router — orchestrates all cross-service calls |
| **Preprocessing** | 8001 | Normalize → Stopwords → Stemming (Porter) — same pipeline for docs and queries |
| **Indexing** | 8002 | Inverted Index, TF-IDF matrix, BM25 index, FAISS, Document Store |
| **Retrieval** | 8003 | TF-IDF, BM25 (tunable k1/b), BERT, Word2Vec, Hybrid Serial/Parallel |
| **Ranking & Eval** | 8004 | MAP, Recall, Precision@10, nDCG |
| **Query Refinement** | 8005 | Spell correction, WordNet synonym expansion, query suggestions |

### Advanced Features

| Service | Port | Responsibility |
|---------|------|----------------|
| **Clustering** | 8006 | K-Means clustering of search results with auto-k (silhouette) and automatic labeling |
| **LTR** | 8010 | Learning-to-Rank using GradientBoosting — trained per dataset, train / rank endpoints |
| **RAG** | 8013 | Retrieval-Augmented Generation with `flan-t5-small` (runs fully offline) |

---

## Datasets

| Dataset | Source | Docs | Test queries + qrels |
|---------|--------|------|----------------------|
| **Quora** | BEIR — `beir/quora/test` | 522,931 | 10,000 queries · 15,675 judgments |
| **Touché-2020** | BEIR — `beir/webis-touche2020/v2` | 382,545 | 49 queries · 2,214 judgments (deep-judged) |

Both are **natural-size, complete BEIR test sets** (no sampling/splitting), used with their **official test queries and qrels**.
Loaded via [`ir-datasets`](https://ir-datasets.com).

> **Antique dataset is forbidden** per project requirements.

---

## Retrieval Models

| Model | Type | Description |
|-------|------|-------------|
| `tfidf` | Sparse (lexical) | Vector Space Model — TF-IDF + cosine similarity |
| `bm25` | Sparse (lexical) | BM25 via the `bm25s` library with UI-tunable k1 and b |
| `bert` | Dense (semantic) | Sentence-BERT (MiniLM) dense retrieval via FAISS (vector store) |
| `word2vec` | Dense (semantic) | Average Word2Vec embeddings + cosine similarity |
| `hybrid_serial` | Hybrid | BM25 candidates → BERT re-ranking (cascade) |
| `hybrid_parallel` | Hybrid | TF-IDF + BM25 + BERT + Word2Vec → RRF / weighted-linear fusion (weights tunable from the UI) |

---

## Quick Start

### Local Development (no Docker)

```bash
# 1. (optional) Start MongoDB — stores original document text, read back by _id
docker run -d -p 27017:27017 --name ir-mongo mongo:7

# 2. Start all services (auto-loads Quora + Touché indexes; runs offline)
.venv\Scripts\python.exe run_local.py --no-reload     # Windows
python run_local.py --no-reload                       # Linux/Mac
#   --core-only   start only the 5 core services + Gateway
#   --service rag start a single service (proves SOA independence)

# 3. Open the browser
#    Frontend : http://localhost:5173
#    API Docs : http://localhost:8000/docs
```

### With Docker

```bash
docker-compose up --build
# Frontend : http://localhost:5173   ·   API Docs : http://localhost:8000/docs
```

### Build datasets (offline pipeline, run once)

```bash
python data/prefetch_models.py                        # cache models for offline use
python data/fast_index.py   --dataset touche          # index (tfidf/bm25/inverted/store)
python data/build_vector_index_fast.py --dataset touche   # BERT / FAISS
python data/build_word2vec.py --dataset touche        # Word2Vec
python data/build_bm25s.py   --dataset touche         # fast BM25 index
python data/train_advanced.py --dataset touche --only ltr # train LTR
python data/run_evaluation.py --dataset touche        # evaluate (qrels) → report
```

### Run tests

```bash
.venv/Scripts/python.exe -m pytest tests/ -v
```

---

## Project Structure

```
information-retrieval-system/
├── services/
│   ├── gateway/          # API Gateway — routes to all services
│   ├── preprocessing/    # Text preprocessing pipeline      :8001
│   ├── indexing/         # Index building + document store   :8002
│   ├── retrieval/        # All six retrieval models          :8003
│   ├── ranking/          # Evaluation metrics                :8004
│   ├── query_refinement/ # Query enhancement                 :8005
│   ├── clustering/       # Documents clustering              :8006
│   ├── ltr/              # Learning to Rank                  :8010
│   └── rag/              # RAG (flan-t5)                     :8013
├── frontend/             # React + Vite + Tailwind CSS       :5173
│   └── src/
│       ├── pages/        # Search · Features · Evaluation · About
│       └── components/   # ResultsView · ClustersView · features/RagView ...
├── data/                 # Dataset/index/eval scripts + persisted indexes
│   ├── indexes/          # Persisted (compressed) index files per dataset
│   └── evaluation_report.json
├── docs/                 # Architecture diagram + report
├── tests/                # Unit tests
├── run_local.py          # Local launcher
└── docker-compose.yml    # All services
```

---

## Evaluation Results

Standard IR metrics computed with each dataset's **official qrels** (Quora: 50-query sample · Touché: full 49 queries):

| Model | Quora MAP | Quora nDCG | | Touché MAP | Touché nDCG |
|-------|:---:|:---:|---|:---:|:---:|
| TF-IDF | 0.660 | 0.783 | | 0.102 | 0.390 |
| BM25 | 0.673 | 0.785 | | **0.187** | **0.498** |
| BERT | 0.407 | 0.549 | | 0.077 | 0.297 |
| Word2Vec | 0.156 | 0.212 | | 0.037 | 0.228 |
| Hybrid-Serial | 0.564 | 0.706 | | 0.125 | 0.329 |
| **Hybrid-Parallel** | **0.690** | **0.789** | | 0.146 | 0.449 |

> The best model depends on the dataset: **Hybrid-Parallel** leads on Quora (short questions),
> while **BM25** leads on Touché (long argument passages) — a known result for argument retrieval.
> Full report: [data/evaluation_report.json](data/evaluation_report.json)

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3 · FastAPI · uvicorn |
| Retrieval | scikit-learn (TF-IDF) · bm25s (BM25) · FAISS (BERT) · gensim (Word2Vec) · sentence-transformers (MiniLM) |
| Features | scikit-learn KMeans (Clustering) · GradientBoosting (LTR) · transformers + flan-t5-small (RAG) |
| NLP / Data | NLTK · ir-datasets (BEIR) · MongoDB |
| Frontend | React · Vite · Tailwind CSS |
| Infrastructure | Docker · docker-compose · offline-capable |

---

## Team

| Member | Responsibility |
|--------|----------------|
| Member 1 | Datasets + Preprocessing (:8001) |
| Member 2 | Indexing + Document store / MongoDB (:8002) |
| Member 3 | Retrieval — Sparse: TF-IDF · BM25 (:8003) |
| Member 4 | Retrieval — Dense + Hybrid: BERT · Word2Vec · Hybrid (:8003) |
| Member 5 | Gateway + Ranking & Evaluation (:8000, :8004) |
| Member 6 | Query Refinement + Frontend (:8005, :5173) |
| Member 7 | Advanced Features: RAG · Clustering · LTR (:8013, :8006, :8010) |
