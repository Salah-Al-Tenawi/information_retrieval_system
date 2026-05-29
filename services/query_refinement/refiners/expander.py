from nltk.corpus import wordnet
import nltk

nltk.download("wordnet", quiet=True)


class QueryExpander:
    """Expands query terms with WordNet synonyms."""

    def expand(self, query: str, max_synonyms: int = 2) -> str:
        tokens = query.split()
        expanded = list(tokens)
        for token in tokens:
            syns = wordnet.synsets(token)
            added = 0
            for syn in syns:
                for lemma in syn.lemmas():
                    word = lemma.name().replace("_", " ")
                    if word != token and word not in expanded and added < max_synonyms:
                        expanded.append(word)
                        added += 1
                if added >= max_synonyms:
                    break
        return " ".join(expanded)
