# System Architecture — IR System 2026

## Overview

The system follows **Service-Oriented Architecture (SOA)**: each component is an independent
FastAPI microservice communicating via HTTP REST through a central API Gateway.

---

## Full Architecture Diagram

```mermaid
graph TB
    classDef user     fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a,font-weight:bold
    classDef frontend fill:#ede9fe,stroke:#7c3aed,color:#4c1d95,font-weight:bold
    classDef gateway  fill:#fef3c7,stroke:#d97706,color:#78350f,font-weight:bold
    classDef core     fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef extra    fill:#cffafe,stroke:#0891b2,color:#164e63
    classDef storage  fill:#fce7f3,stroke:#db2777,color:#831843
    classDef dataset  fill:#f1f5f9,stroke:#64748b,color:#1e293b

    %% ── User & Frontend ─────────────────────────────────
    USER(["👤 User"]):::user
    FE["🖥️  Frontend\nReact · Vite · Tailwind CSS\n━━━━━━━━━━━━━━\nSearch · Features · Evaluation\nport 5173"]:::frontend

    %% ── Gateway ─────────────────────────────────────────
    GW["🔀  API Gateway\nFastAPI  ·  12 routers\n━━━━━━━━━━━━━━\nport 8000"]:::gateway

    %% ── Core Services ────────────────────────────────────
    subgraph CORE["  ⚙️  Core Services  "]
        PP["Preprocessing\n─────────────\nNormalize\nStopword Removal\nStemmer (Porter/Snowball)\nLemmatizer (spaCy)\n8001"]:::core
        IDX["Indexing\n─────────────\nInverted Index\nTF-IDF Matrix\nBM25 Index\nFAISS Vector Index\nDocument Store\n8002"]:::core
        RET["Retrieval\n─────────────\nVSM / TF-IDF\nBM25 (k1, b)\nBERT · Word2Vec\nHybrid Serial\nHybrid Parallel (RRF)\n8003"]:::core
        RNK["Ranking & Evaluation\n─────────────\nMAP\nRecall\nPrecision@10\nnDCG\n8004"]:::core
        QR["Query Refinement\n─────────────\nSpell Correction\nSynonym Expansion\nQuery Suggestions\n8005"]:::core
        CLU["Clustering\n─────────────\nK-Means\nAuto-labeling\n8006"]:::core
    end

    %% ── Additional Features ──────────────────────────────
    subgraph EXTRA["  🚀  Additional Features  "]
        ML["Multilingual\n─────────────\nparaphrase-multilingual\n-MiniLM-L12-v2\n50+ languages\n8007"]:::extra
        TD["Topic Detection\n─────────────\nLatent Dirichlet\nAllocation (LDA)\n8008"]:::extra
        PER["Personalization\n─────────────\nTF-IDF User Profiles\n70/30 Score Blending\n8009"]:::extra
        LTR["Learning to Rank\n─────────────\nGradientBoosting\n5 features\ntrain / rank\n8010"]:::extra
        CRW["Web Crawling\n─────────────\nAsync BFS\nBeautifulSoup\nAuto-Index\n8011"]:::extra
        DST["Distributed IR\n─────────────\nParallel Shards\nRRF · Score Fusion\n8012"]:::extra
        RAG["RAG\n─────────────\nflan-t5-small\nExtractive Fallback\n8013"]:::extra
        AGT["Agents\n─────────────\nfocused\nexploratory\ncomparison\n8014"]:::extra
    end

    %% ── Data Storage ─────────────────────────────────────
    subgraph STORE["  💾  Persistent Storage  "]
        FIDX[("Indexes\ndata/indexes/\nbm25.pkl · tfidf.npz\nfaiss · inverted.pkl")]:::storage
        DOCS[("Document Store\nstore.pkl\ntitle · snippet")]:::storage
        LTRM[("LTR Models\ndata/ltr_models/\n*.pkl")]:::storage
    end

    %% ── Datasets ─────────────────────────────────────────
    subgraph DS["  📦  Datasets (BEIR)  "]
        D1[("Quora\n522K docs\n+qrels")]:::dataset
        D2[("FEVER\n250K docs\n+qrels")]:::dataset
    end

    %% ── Connections ──────────────────────────────────────

    %% User → Frontend → Gateway
    USER -->|"HTTP"| FE
    FE   -->|"REST API\nJSON"| GW

    %% Gateway → Core
    GW -->|"/search"| PP
    GW -->|"/index"| IDX
    GW -->|"/search"| RET
    GW -->|"/evaluate"| RNK
    GW -->|"/refine"| QR
    GW -->|"/cluster"| CLU

    %% Gateway → Additional
    GW -->|"/multilingual"| ML
    GW -->|"/topics"| TD
    GW -->|"/personalization"| PER
    GW -->|"/ltr"| LTR
    GW -->|"/crawl"| CRW
    GW -->|"/distributed"| DST
    GW -->|"/rag"| RAG
    GW -->|"/agents"| AGT

    %% Storage connections
    IDX <-->|"read/write"| FIDX
    IDX <-->|"read/write"| DOCS
    RET -->|"read"| FIDX
    LTR <-->|"read/write"| LTRM

    %% Datasets → Indexing
    D1 & D2 -->|"ir-datasets\nBEIR"| IDX

    %% Inter-service calls
    RAG -->|"retrieve"| RET
    RAG -->|"snippets"| IDX
    AGT -->|"retrieve"| RET
    AGT -->|"refine"| QR
    AGT -->|"snippets"| IDX
    DST -->|"shard search"| RET
    CRW -->|"bulk index"| IDX
```

---

## Communication Protocol

All inter-service communication uses **HTTP REST** with JSON payloads.

| Pattern | Usage |
|---------|-------|
| `POST /search/` | User query → results |
| `POST /index/build/{dataset}` | Build indexes from raw data |
| `POST /evaluate/` | Compute IR metrics on a model |
| `POST /rag/query` | RAG pipeline |
| `POST /agents/search` | Agentic retrieval |

---

## Service Responsibilities

### Core Services

| Service | Port | Responsibility |
|---------|------|----------------|
| API Gateway | 8000 | Central router, orchestrates cross-service calls |
| Preprocessing | 8001 | Text normalization, stemming, lemmatization |
| Indexing | 8002 | Build & serve all index types + document store |
| Retrieval | 8003 | VSM, BM25, BERT, Word2Vec, Hybrid Serial/Parallel |
| Ranking & Eval | 8004 | MAP, Recall, P@10, nDCG computation |
| Query Refinement | 8005 | Spell correction, synonym expansion, suggestions |
| Clustering | 8006 | K-Means on search results with auto-labeling |

### Additional Features

| Service | Port | Responsibility |
|---------|------|----------------|
| Multilingual | 8007 | Cross-language retrieval via multilingual embeddings |
| Topic Detection | 8008 | LDA-based topic modeling and detection |
| Personalization | 8009 | User profile building and personalized re-ranking |
| LTR | 8010 | Learning-to-Rank with gradient boosting |
| Crawling | 8011 | Async web crawler with auto-indexing |
| Distributed IR | 8012 | Parallel shard retrieval with result fusion |
| RAG | 8013 | Retrieval-Augmented Generation |
| Agents | 8014 | Autonomous multi-strategy IR agents |

---

## Data Flow — Standard Search Query

```
User types query
      │
      ▼
  Frontend (:5173)
      │  POST /search/  {query, dataset, model}
      ▼
  API Gateway (:8000)
      │
      ├─► Preprocessing (:8001)  →  tokenize + stem query
      │
      ├─► QueryRefinement (:8005) →  spell-correct + expand (optional)
      │
      ├─► Retrieval (:8003)  →  rank top-k documents
      │         │
      │         └─► reads indexes from disk (bm25.pkl / tfidf.npz / faiss)
      │
      └─► Indexing (:8002)  →  fetch title + snippet for each result
              │
              └─► reads Document Store (store.pkl)
      │
      ▼
  Gateway assembles response
      │
      ▼
  Frontend renders results
```

---

## SOA Design Principles Applied

| Principle | Implementation |
|-----------|----------------|
| **Loose Coupling** | Services communicate only via HTTP — no shared code at runtime |
| **Independent Deployability** | Each service has its own `requirements.txt` + `Dockerfile` |
| **Single Responsibility** | Each service owns one domain (indexing ≠ retrieval ≠ ranking) |
| **Reusability** | Preprocessing and Indexing are called by RAG, Agents, Crawling |
| **Scalability** | Distributed IR service adds horizontal shard scaling |
