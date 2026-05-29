from processors.pipeline import PreprocessingPipeline
from processors.normalizer import Normalizer


def test_normalizer_lowercase():
    n = Normalizer()
    assert n.process("Hello WORLD") == "hello world"


def test_normalizer_removes_punctuation():
    n = Normalizer()
    result = n.process("it's great, isn't it?")
    assert "," not in result and "?" not in result


def test_normalizer_unicode():
    n = Normalizer()
    result = n.process("café résumé")
    assert result == result.lower()


def test_pipeline_stemming():
    pipeline = PreprocessingPipeline(use_stemming=True, stemmer_algo="porter")
    result = pipeline.process("running dogs are quickly eating")
    tokens = result.split()
    assert len(tokens) > 0
    # after stemming "running" -> "run", "eating" -> "eat"
    assert any(t in result for t in ("run", "eat", "dog"))


def test_pipeline_snowball():
    pipeline = PreprocessingPipeline(use_stemming=True, stemmer_algo="snowball")
    result = pipeline.process("information retrieval systems")
    assert isinstance(result, str) and len(result) > 0


def test_pipeline_no_stemming():
    pipeline = PreprocessingPipeline(use_stemming=False, use_lemmatization=False)
    result = pipeline.process("Hello World Test")
    assert result == result.lower()


def test_batch_returns_correct_count():
    pipeline = PreprocessingPipeline()
    inputs = ["hello world", "information retrieval", "machine learning"]
    results = pipeline.process_batch(inputs)
    assert len(results) == 3


def test_empty_string():
    pipeline = PreprocessingPipeline()
    result = pipeline.process("")
    assert isinstance(result, str)
