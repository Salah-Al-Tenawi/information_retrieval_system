from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import search, index, evaluate, cluster

app = FastAPI(
    title="IR System — API Gateway",
    version="1.0.0",
    description="Central gateway for the Information Retrieval System",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(search.router)
app.include_router(index.router)
app.include_router(evaluate.router)
app.include_router(cluster.router)


@app.get("/health")
def health():
    return {"status": "ok", "service": "gateway"}


@app.get("/")
def root():
    return {
        "project": "Information Retrieval System 2026",
        "docs": "/docs",
        "services": {
            "preprocessing": ":8001",
            "indexing": ":8002",
            "retrieval": ":8003",
            "ranking": ":8004",
            "query_refinement": ":8005",
            "clustering": ":8006",
        },
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
