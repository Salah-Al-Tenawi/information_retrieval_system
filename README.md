# Information Retrieval System 2026

A full-featured Information Retrieval engine built with **Service-Oriented Architecture (SOA)** in Python.
Supports TF-IDF, BM25, BERT embeddings, and Hybrid retrieval across two large IR benchmark datasets.

---

## Architecture

```
┌──────────────────────────────────────────────────────┐
│              Streamlit Frontend  :8501               │
└─────────────────────┬────────────────────────────────┘
                      │ HTTP
┌─────────────────────▼────────────────────────────────┐
│                 API Gateway  :8000                    │
└──┬───────────┬──────────┬──────────┬─────────────────┘
   │           │          │          │          │
:8001       :8002      :8003      :8004      :8005
Preproc   Indexing  Retrieval  Ranking   QueryRefine
```

## Services

| Service | Port | Responsibility |
|---------|------|----------------|
| **API Gateway** | 8000 | Routes all requests, orchestrates inter-service calls |
| **Preprocessing** | 8001 | Normalize → Stopwords → Stem/Lemmatize |
| **Indexing** | 8002 | Inverted Index, TF-IDF matrix, BM25, FAISS vector index |
| **Retrieval** | 8003 | VSM/TF-IDF, BM25, BERT, Word2Vec, Hybrid Serial/Parallel |
| **Ranking & Eval** | 8004 | MAP, Recall, P@10, nDCG |
| **Query Refinement** | 8005 | Spell correction, synonym expansion, query suggestions |
| **Frontend** | 8501 | Streamlit UI |

## Datasets

| Dataset | ir-datasets ID | Docs | Description |
|---------|---------------|------|-------------|
| **Robust04** | `disks45/nocr/trec-robust-2004` | ~528K | TREC news articles, 250 queries + qrels |
| **TREC-News** | `trec-news/2018` | ~600K | Washington Post news, 50 topics + qrels |

> ⚠️ Antique dataset is **not used** per project requirements.

## Retrieval Models

| Model | Description |
|-------|-------------|
| `tfidf` | Vector Space Model with TF-IDF and cosine similarity |
| `bm25` | BM25 Okapi with tunable k1 and b parameters |
| `bert` | Sentence-BERT dense retrieval via FAISS |
| `word2vec` | Average Word2Vec embeddings with cosine similarity |
| `hybrid_serial` | BM25 candidates → BERT re-ranking (cascade) |
| `hybrid_parallel` | BM25 + TF-IDF + BERT in parallel → RRF fusion |

## Quick Start

### With Docker (recommended)

```bash
# 1. Copy env file
cp .env.example .env

# 2. Build and start all services
docker-compose up --build

# 3. In a new terminal, download and index datasets
python data/download_datasets.py

# 4. Open browser
# Frontend:  http://localhost:8501
# API docs:  http://localhost:8000/docs
```

### Local Development (without Docker)

```bash
# 1. Create virtual environment
python -m venv .venv
.venv\Scripts\activate       # Windows
# source .venv/bin/activate  # Linux/Mac

# 2. Install dependencies
pip install -r requirements.txt
python -m spacy download en_core_web_sm

# 3. Run all services locally
python run_local.py

# 4. Index datasets
python data/download_datasets.py
```

### Run Tests

```bash
pytest tests/ -v
```

## Project Structure

```
information-retrieval-system/
├── services/
│   ├── gateway/          # API Gateway (FastAPI)
│   ├── preprocessing/    # Text preprocessing pipeline
│   ├── indexing/         # Index building and storage
│   ├── retrieval/        # Retrieval models
│   ├── ranking/          # Evaluation metrics
│   └── query_refinement/ # Query enhancement
├── shared/               # Shared models, config, utils
├── frontend/             # Streamlit web UI
├── data/                 # Dataset scripts and storage
├── tests/                # Unit tests
└── docker-compose.yml
```

## Evaluation Metrics

The system computes the following metrics per model per dataset:

- **MAP** — Mean Average Precision
- **Recall** — Average recall across all queries
- **P@10** — Precision at rank 10
- **nDCG** — Normalized Discounted Cumulative Gain

Evaluation runs before and after applying additional features to measure their impact.

## Additional Features

- **RAG** — Retrieval-Augmented Generation (extra feature)
- **Vector Stores** — FAISS-backed dense retrieval
- **Multilingual** — Multilingual sentence-transformers support
- **Document Clustering** — K-means topic grouping

## Team

| Member | Role |
|--------|------|
| Member 1 | Data Engineer — Datasets + Preprocessing Service |
| Member 2 | Index Engineer — Inverted Index + TF-IDF + BM25 |
| Member 3 | Retrieval Eng. — VSM + BM25 Retriever |
| Member 4 | Retrieval Eng. — Embeddings + FAISS + Hybrid |
| Member 5 | Backend Lead — API Gateway + Ranking/Evaluation |
| Member 6 | Full-Stack — Query Refinement + Frontend UI |

## Tech Stack

Python 3.11 · FastAPI · scikit-learn · rank-bm25 · FAISS · sentence-transformers · gensim · spaCy · NLTK · Streamlit · Docker
