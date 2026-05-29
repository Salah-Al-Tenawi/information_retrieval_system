from fastapi import FastAPI
from pydantic import BaseModel
from evaluators.metrics import evaluate_run

app = FastAPI(title="Ranking & Evaluation Service", version="1.0.0")


class EvaluateRequest(BaseModel):
    model: str
    dataset: str
    results_per_query: list[list[str]]   # list of ranked doc_id lists
    qrels: list[list[str]]               # list of relevant doc_id lists per query


class EvaluateResponse(BaseModel):
    model: str
    dataset: str
    MAP: float
    Recall: float
    P_at_10: float
    nDCG: float
    num_queries: int


@app.get("/health")
def health():
    return {"status": "ok", "service": "ranking"}


@app.post("/evaluate", response_model=EvaluateResponse)
def evaluate(req: EvaluateRequest):
    qrels_sets = [set(q) for q in req.qrels]
    metrics = evaluate_run(req.results_per_query, qrels_sets)
    return EvaluateResponse(
        model=req.model,
        dataset=req.dataset,
        MAP=metrics["MAP"],
        Recall=metrics["Recall"],
        P_at_10=metrics["P@10"],
        nDCG=metrics["nDCG"],
        num_queries=metrics["num_queries"],
    )


@app.post("/compare")
def compare_models(evaluations: list[EvaluateRequest]):
    results = []
    for req in evaluations:
        qrels_sets = [set(q) for q in req.qrels]
        metrics = evaluate_run(req.results_per_query, qrels_sets)
        results.append({"model": req.model, "dataset": req.dataset, **metrics})
    return {"comparison": results}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8004)
