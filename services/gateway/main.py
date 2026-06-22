from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import (
    search, index, evaluate,
    multilingual, ltr, rag,
)

app = FastAPI(
    title="IR System — API Gateway",
    version="2.0.0",
    description="Central gateway for the Information Retrieval System",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Core services
app.include_router(search.router)
app.include_router(index.router)
app.include_router(evaluate.router)

# Additional features (presentation set: RAG + Multilingual + LTR)
app.include_router(multilingual.router)
app.include_router(ltr.router)
app.include_router(rag.router)


@app.get("/health")
def health():
    return {"status": "ok", "service": "gateway", "version": "2.0.0"}


@app.get("/")
def root():
    return {
        "project": "Information Retrieval System 2026",
        "docs": "/docs",
        "services": {
            "preprocessing":  ":8001",
            "indexing":       ":8002",
            "retrieval":      ":8003",
            "ranking":        ":8004",
            "query_refinement": ":8005",
            "multilingual":   ":8007",
            "ltr":            ":8010",
            "rag":            ":8013",
        },
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
