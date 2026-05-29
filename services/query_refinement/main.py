from fastapi import FastAPI
from pydantic import BaseModel
from refiners.spell_checker import QuerySpellChecker
from refiners.expander import QueryExpander
from refiners.suggester import QuerySuggester

app = FastAPI(title="Query Refinement Service", version="1.0.0")

_spell_checker = QuerySpellChecker()
_expander = QueryExpander()
_suggester = QuerySuggester()


class RefineRequest(BaseModel):
    query: str
    correct_spelling: bool = True
    expand_synonyms: bool = False
    record_history: bool = True


class RefineResponse(BaseModel):
    original: str
    refined: str
    corrections: list[str]
    expanded: bool


class SuggestRequest(BaseModel):
    prefix: str
    top_k: int = 5


@app.get("/health")
def health():
    return {"status": "ok", "service": "query_refinement"}


@app.post("/refine", response_model=RefineResponse)
def refine(req: RefineRequest):
    query = req.query
    corrections = []

    if req.correct_spelling:
        misspelled = _spell_checker.misspelled(query)
        query = _spell_checker.correct(query)
        corrections = misspelled

    expanded = False
    if req.expand_synonyms:
        query = _expander.expand(query)
        expanded = True

    if req.record_history:
        _suggester.record(req.query)

    return RefineResponse(original=req.query, refined=query, corrections=corrections, expanded=expanded)


@app.post("/suggest")
def suggest(req: SuggestRequest):
    return {"suggestions": _suggester.suggest(req.prefix, req.top_k)}


@app.get("/history")
def history(last_n: int = 10):
    return {"history": _suggester.history(last_n)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8005)
