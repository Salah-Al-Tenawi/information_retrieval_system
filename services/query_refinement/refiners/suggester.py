from collections import defaultdict


class QuerySuggester:
    """Suggests queries based on user search history."""

    def __init__(self):
        self._history: list[str] = []
        self._freq: dict[str, int] = defaultdict(int)

    def record(self, query: str) -> None:
        self._history.append(query)
        self._freq[query.lower()] += 1

    def suggest(self, prefix: str, top_k: int = 5) -> list[str]:
        prefix_lower = prefix.lower()
        matches = [
            (q, freq) for q, freq in self._freq.items()
            if q.startswith(prefix_lower)
        ]
        matches.sort(key=lambda x: x[1], reverse=True)
        return [q for q, _ in matches[:top_k]]

    def history(self, last_n: int = 10) -> list[str]:
        return self._history[-last_n:]
