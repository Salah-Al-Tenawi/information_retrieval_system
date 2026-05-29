import sys
sys.path.insert(0, "services/preprocessing")

from processors.pipeline import PreprocessingPipeline


def test_normalization():
    pipeline = PreprocessingPipeline(use_stemming=False)
    result = pipeline.process("Hello, World! This is a TEST.")
    assert result == result.lower()
    assert "," not in result


def test_stemming():
    pipeline = PreprocessingPipeline(use_stemming=True, stemmer_algo="porter")
    result = pipeline.process("running dogs are quickly eating")
    assert "run" in result or "dog" in result


def test_batch():
    pipeline = PreprocessingPipeline()
    results = pipeline.process_batch(["hello world", "information retrieval"])
    assert len(results) == 2
