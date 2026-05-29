import spacy
from .base import BaseProcessor

_nlp = None


def _get_nlp():
    global _nlp
    if _nlp is None:
        _nlp = spacy.load("en_core_web_sm", disable=["parser", "ner"])
    return _nlp


class Lemmatizer(BaseProcessor):
    def process(self, text: str) -> str:
        nlp = _get_nlp()
        doc = nlp(text)
        return " ".join(token.lemma_ for token in doc if not token.is_stop and not token.is_punct)
