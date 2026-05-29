from nltk.stem import PorterStemmer, SnowballStemmer
from nltk.tokenize import word_tokenize
from .base import BaseProcessor


class Stemmer(BaseProcessor):
    def __init__(self, algorithm: str = "porter"):
        if algorithm == "snowball":
            self._stemmer = SnowballStemmer("english")
        else:
            self._stemmer = PorterStemmer()

    def process(self, text: str) -> str:
        tokens = word_tokenize(text)
        return " ".join(self._stemmer.stem(t) for t in tokens)
