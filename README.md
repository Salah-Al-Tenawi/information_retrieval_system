# Information Retrieval System 2026

A full-featured Information Retrieval engine built with **Service-Oriented Architecture (SOA)** using Python and FastAPI.
Supports TF-IDF, BM25, BERT embeddings, Word2Vec, Hybrid retrieval (Serial/Parallel), and 10 advanced IR
features (RAG, Agents, Multilingual, Clustering, Topic Detection, Personalization, LTR, Crawling,
Distributed IR, Vector Stores) across two large benchmark datasets (Quora 522K + FEVER 250K).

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

    USER(["👤 User"]):::user
    FE["🖥️ Frontend\nReact · Vite · Tailwind\n:5173"]:::frontend
    GW["🔀 API Gateway\nFastAPI · 12 routers\n:8000"]:::gateway

    subgraph CORE["⚙️ Core Services"]
        PP["Preprocessing\n:8001\nNormalize·Stem·Lemmatize"]:::core
        IDX["Indexing\n:8002\nInverted·TF-IDF·BM25·FAISS"]:::core
        RET["Retrieval\n:8003\nVSM·BM25·BERT·Word2Vec\nHybrid Serial/Parallel"]:::core
        RNK["Ranking & Eval\n:8004\nMAP·Recall·P@10·nDCG"]:::core
        QR["Query Refinement\n:8005\nSpell·Synonyms·History"]:::core
        CLU["Clustering\n:8006\nK-Means·Auto-label"]:::core
    end

    subgraph EXTRA["🚀 Additional Features"]
        ML["Multilingual\n:8007\n50+ languages"]:::extra
        TD["Topic Detection\n:8008\nLDA"]:::extra
        PER["Personalization\n:8009\nUser Profiles"]:::extra
        LTR["LTR\n:8010\nGradientBoosting"]:::extra
        CRW["Crawling\n:8011\nBFS·Auto-Index"]:::extra
        DST["Distributed IR\n:8012\nShards·RRF"]:::extra
        RAG["RAG\n:8013\nflan-t5·Extractive"]:::extra
        AGT["Agents\n:8014\nfocused·exploratory\ncomparison"]:::extra
    end

    subgraph STORE["💾 Persistent Storage"]
        FIDX[("Indexes\ndata/indexes/\nbm25·tfidf·faiss")]:::storage
        DOCS[("Document Store\nMongoDB · docs_<dataset>")]:::storage
    end

    USER -->|HTTP| FE
    FE   -->|REST JSON| GW
    GW --> PP & IDX & RET & RNK & QR & CLU
    GW --> ML & TD & PER & LTR & CRW & DST & RAG & AGT
    IDX <-->|read/write| FIDX & DOCS
    RET -->|read| FIDX
    RAG -->|retrieve| RET
    AGT -->|retrieve| RET
    AGT -->|refine| QR
    DST -->|shard search| RET
    CRW -->|bulk index| IDX
```

> 📐 Full detailed diagram with data flow: [docs/architecture.md](docs/architecture.md)

---

## Services

### Core Services

| Service | Port | Responsibility |
|---------|------|----------------|
| **API Gateway** | 8000 | Central router — orchestrates all cross-service calls |
| **Preprocessing** | 8001 | Normalize → Stopwords → Stem (Porter/Snowball) → Lemmatize (spaCy) |
| **Indexing** | 8002 | Inverted Index, TF-IDF matrix, BM25 Index, FAISS, Document Store |
| **Retrieval** | 8003 | VSM/TF-IDF, BM25 (tunable k1/b), BERT, Word2Vec, Hybrid Serial/Parallel (RRF) |
| **Ranking & Eval** | 8004 | MAP, Recall, Precision@10, nDCG |
| **Query Refinement** | 8005 | Spell correction, WordNet synonym expansion, query suggestions |
| **Clustering** | 8006 | K-Means on search results with automatic topic labeling |

### Additional Features

| Service | Port | Responsibility |
|---------|------|----------------|
| **Multilingual** | 8007 | Cross-language retrieval via `paraphrase-multilingual-MiniLM-L12-v2` (50+ languages) |
| **Topic Detection** | 8008 | Latent Dirichlet Allocation — corpus topics + per-query detection |
| **Personalization** | 8009 | TF-IDF user profiles, 70/30 blended re-ranking |
| **LTR** | 8010 | Learning-to-Rank using GradientBoosting — train / rank endpoints |
| **Crawling** | 8011 | Async BFS web crawler + automatic indexing into the IR system |
| **Distributed IR** | 8012 | Parallel shard retrieval with RRF / score fusion |
| **RAG** | 8013 | Retrieval-Augmented Generation with `flan-t5-small` + extractive fallback |
| **Agents** | 8014 | Autonomous IR agents: focused / exploratory / comparison strategies |

---

## Datasets

| Dataset | Source | Docs | Queries + qrels |
|---------|--------|------|-----------------|
| **Quora** | BEIR benchmark | 522K | 10K queries + relevance labels |
| **FEVER** | BEIR benchmark | 250K | 6K queries + relevance labels |

> ⚠️ **Antique dataset is forbidden** per project requirements.

---

## Retrieval Models

| Model | Type | Description |
|-------|------|-------------|
| `tfidf` | Sparse | Vector Space Model — TF-IDF + cosine similarity |
| `bm25` | Sparse | BM25 Okapi with UI-tunable k1 and b parameters |
| `bert` | Dense | Sentence-BERT dense retrieval via FAISS |
| `word2vec` | Dense | Average Word2Vec embeddings + cosine similarity |
| `hybrid_serial` | Hybrid | BM25 candidates → BERT re-ranking (cascade) |
| `hybrid_parallel` | Hybrid | TF-IDF + BM25 + BERT in parallel → RRF fusion |

---

## Quick Start

### Local Development (no Docker)

```bash
# 1. Activate virtual environment
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # Linux/Mac

# 2. Install missing packages
pip install langdetect==1.0.9 pymongo==4.7.2

# 3. Start MongoDB (document store — original docs read back by _id)
docker run -d -p 27017:27017 --name ir-mongo mongo:7

# 4. Start all services
python run_local.py             # all 14 services
python run_local.py --core-only # core 7 only (faster)

# 5. Start frontend (new terminal)
cd frontend && npm run dev

# 6. Open browser
# Frontend : http://localhost:5173
# API Docs : http://localhost:8000/docs
```

### With Docker

```bash
docker-compose up --build
# Frontend : http://localhost:5173
# API Docs : http://localhost:8000/docs
```

### Download & Index Datasets

```bash
python data/download_datasets.py      # download Quora + FEVER
python data/build_vector_index.py     # build FAISS index for BERT/Word2Vec
python data/migrate_to_mongo.py       # load original document text into MongoDB
```

### Run Tests

```bash
pytest tests/ -v
```

---

## Project Structure

```
information-retrieval-system/
├── services/
│   ├── gateway/          # API Gateway — 12 routers
│   ├── preprocessing/    # Text preprocessing pipeline
│   ├── indexing/         # Index building and document store
│   ├── retrieval/        # All retrieval models
│   ├── ranking/          # Evaluation metrics
│   ├── query_refinement/ # Query enhancement
│   ├── clustering/       # Document clustering
│   ├── multilingual/     # Cross-language retrieval  :8007
│   ├── topic_detection/  # LDA topic modeling         :8008
│   ├── personalization/  # User profiles + reranking  :8009
│   ├── ltr/              # Learning to Rank            :8010
│   ├── crawling/         # Web crawler                 :8011
│   ├── distributed_ir/   # Distributed retrieval       :8012
│   ├── rag/              # RAG (flan-t5)               :8013
│   └── agents/           # IR Agents                   :8014
├── frontend/             # React + Vite + Tailwind CSS  :5173
│   └── src/
│       ├── pages/        # Search · Features · Evaluation · About
│       └── components/features/  # RAG · Agents · Multilingual · Topics · Crawling · Distributed
├── shared/               # Shared Pydantic models
├── data/                 # Dataset scripts + indexes
│   └── indexes/          # Persisted index files per dataset
├── docs/                 # Architecture diagrams
├── tests/                # Unit tests
├── run_local.py          # Local launcher (--core-only flag)
└── docker-compose.yml    # All 14 services
```

---

## Evaluation Results

Metrics computed on Quora dataset (522K documents):

| Model | MAP | Recall | P@10 | nDCG |
|-------|-----|--------|------|------|
| TF-IDF | — | — | — | — |
| BM25 | — | — | — | — |
| Hybrid Parallel | — | — | — | — |

> Full evaluation report: [data/evaluation_report.json](data/evaluation_report.json)

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.11 · FastAPI · uvicorn |
| IR Models | scikit-learn · rank-bm25 · FAISS · sentence-transformers · gensim |
| NLP | spaCy · NLTK · transformers (flan-t5) |
| Frontend | React 18 · Vite · Tailwind CSS |
| Infrastructure | Docker · docker-compose |
| Datasets | BEIR benchmark via ir-datasets |

---

## Team

| Member | Service Owned |
|--------|--------------|
| Member 1 | Datasets + Preprocessing (:8001) |
| Member 2 | Indexing (:8002) |
| Member 3 | Retrieval — Sparse (:8003) |
| Member 4 | Retrieval — Dense + Hybrid (:8003) |
| Member 5 | Gateway + Ranking/Eval (:8000, :8004) |
| Member 6 | Query Refinement + Frontend (:8005, :5173) |
| Member 7 | Additional Features (:8007–:8014) |
