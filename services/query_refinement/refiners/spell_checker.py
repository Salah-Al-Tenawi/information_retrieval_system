from spellchecker import SpellChecker


class QuerySpellChecker:
    def __init__(self):
        self._checker = SpellChecker()

    def correct(self, query: str) -> str:
        tokens = query.split()
        corrected = [self._checker.correction(t) or t for t in tokens]
        return " ".join(corrected)

    def misspelled(self, query: str) -> list[str]:
        return list(self._checker.unknown(query.split()))
