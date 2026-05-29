from .base import BaseProcessor


class Tokenizer(BaseProcessor):
    def process(self, text: str) -> str:
        return text

    def tokenize(self, text: str) -> list[str]:
        return text.split()
