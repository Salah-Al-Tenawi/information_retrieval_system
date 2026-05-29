from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
import nltk
from .base import BaseProcessor

nltk.download("stopwords", quiet=True)
nltk.download("punkt", quiet=True)

_STOPWORDS = set(stopwords.words("english"))


class StopwordRemover(BaseProcessor):
    def process(self, text: str) -> str:
        tokens = word_tokenize(text)
        return " ".join(t for t in tokens if t.lower() not in _STOPWORDS)
