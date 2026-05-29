import re
import unicodedata
from .base import BaseProcessor


class Normalizer(BaseProcessor):
    def process(self, text: str) -> str:
        text = unicodedata.normalize("NFKD", text)
        text = text.lower()
        text = re.sub(r"[^a-z0-9\s]", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text
