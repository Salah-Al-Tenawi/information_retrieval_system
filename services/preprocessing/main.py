from fastapi import FastAPI
from pydantic import BaseModel
from processors.pipeline import PreprocessingPipeline

app = FastAPI(title="Preprocessing Service", version="1.0.0")

_pipelines: dict[str, PreprocessingPipeline] = {}


def _get_pipeline(use_stemming: bool, use_lemmatization: bool, stemmer_algo: str) -> PreprocessingPipeline:
    key = f"{use_stemming}_{use_lemmatization}_{stemmer_algo}"
    if key not in _pipelines:
        _pipelines[key] = PreprocessingPipeline(
            use_stemming=use_stemming,
            use_lemmatization=use_lemmatization,
            stemmer_algo=stemmer_algo,
        )
    return _pipelines[key]


class PreprocessRequest(BaseModel):
    text: str
    use_stemming: bool = True
    use_lemmatization: bool = False
    stemmer_algo: str = "porter"


class PreprocessBatchRequest(BaseModel):
    texts: list[str]
    use_stemming: bool = True
    use_lemmatization: bool = False
    stemmer_algo: str = "porter"


class PreprocessResponse(BaseModel):
    processed: str


class PreprocessBatchResponse(BaseModel):
    processed: list[str]


@app.get("/health")
def health():
    return {"status": "ok", "service": "preprocessing"}


@app.post("/process", response_model=PreprocessResponse)
def process(req: PreprocessRequest):
    pipeline = _get_pipeline(req.use_stemming, req.use_lemmatization, req.stemmer_algo)
    return {"processed": pipeline.process(req.text)}


@app.post("/process/batch", response_model=PreprocessBatchResponse)
def process_batch(req: PreprocessBatchRequest):
    pipeline = _get_pipeline(req.use_stemming, req.use_lemmatization, req.stemmer_algo)
    return {"processed": pipeline.process_batch(req.texts)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
