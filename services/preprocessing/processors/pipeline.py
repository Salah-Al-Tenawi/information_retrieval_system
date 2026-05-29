from .normalizer import Normalizer
from .stopword_remover import StopwordRemover
from .stemmer import Stemmer
from .lemmatizer import Lemmatizer


class PreprocessingPipeline:
    """
    Configurable preprocessing pipeline.
    Steps execute in order: normalize → remove stopwords → stem or lemmatize.
    """

    def __init__(
        self,
        use_stemming: bool = True,
        use_lemmatization: bool = False,
        stemmer_algo: str = "porter",
    ):
        self._steps = [Normalizer(), StopwordRemover()]

        if use_lemmatization:
            self._steps.append(Lemmatizer())
        elif use_stemming:
            self._steps.append(Stemmer(algorithm=stemmer_algo))

    def process(self, text: str) -> str:
        for step in self._steps:
            text = step.process(text)
        return text

    def process_batch(self, texts: list[str]) -> list[str]:
        return [self.process(t) for t in texts]
