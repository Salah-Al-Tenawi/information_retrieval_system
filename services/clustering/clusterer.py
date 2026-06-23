"""
Document clustering using K-Means on TF-IDF vectors.
Groups search results into topical clusters with automatic labeling.
"""
import numpy as np
from sklearn.cluster import KMeans, MiniBatchKMeans
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import silhouette_score
from collections import defaultdict
from dataclasses import dataclass, field


@dataclass
class Cluster:
    id: int
    label: str
    doc_ids: list[str] = field(default_factory=list)
    top_terms: list[str] = field(default_factory=list)
    size: int = 0

    def to_dict(self) -> dict:
        return {
            "id":        self.id,
            "label":     self.label,
            "doc_ids":   self.doc_ids,
            "top_terms": self.top_terms,
            "size":      self.size,
        }


class DocumentClusterer:

    def cluster_results(
        self,
        doc_ids: list[str],
        texts: list[str],
        n_clusters: int | None = None,
        max_clusters: int = 6,
    ) -> list[Cluster]:
        """
        Cluster a list of documents. Automatically selects k if n_clusters is None.
        Returns clusters sorted by size descending.
        """
        if len(texts) < 2:
            return [Cluster(id=0, label="All Results", doc_ids=doc_ids,
                            top_terms=[], size=len(doc_ids))]

        # Build TF-IDF matrix
        vec = TfidfVectorizer(max_features=5000, stop_words="english",
                              ngram_range=(1, 2), min_df=1)
        try:
            matrix = vec.fit_transform(texts)
        except ValueError:
            return [Cluster(id=0, label="All Results", doc_ids=doc_ids,
                            top_terms=[], size=len(doc_ids))]

        # Choose k automatically via silhouette if not given
        k = n_clusters or self._best_k(matrix, max_k=min(max_clusters, len(texts) - 1))
        k = max(2, min(k, len(texts) - 1))

        # K-Means (MiniBatch for speed on large sets)
        if len(texts) > 500:
            km = MiniBatchKMeans(n_clusters=k, random_state=42, n_init=3)
        else:
            km = KMeans(n_clusters=k, random_state=42, n_init=10)
        labels = km.fit_predict(matrix)

        # Extract top terms per cluster from centroid
        feature_names = vec.get_feature_names_out()
        clusters: list[Cluster] = []
        for cid in range(k):
            members = [i for i, l in enumerate(labels) if l == cid]
            if not members:
                continue
            centroid = km.cluster_centers_[cid]
            top_idx  = centroid.argsort()[::-1][:5]
            top_terms = [feature_names[i] for i in top_idx]
            label = self._label_cluster(top_terms)
            clusters.append(Cluster(
                id=cid,
                label=label,
                doc_ids=[doc_ids[i] for i in members],
                top_terms=top_terms,
                size=len(members),
            ))

        clusters.sort(key=lambda c: c.size, reverse=True)
        # Re-number after sort
        for i, c in enumerate(clusters):
            c.id = i
        return clusters

    def _best_k(self, matrix, max_k: int = 6) -> int:
        if max_k < 2:
            return 2
        best_k, best_score = 2, -1.0
        for k in range(2, max_k + 1):
            try:
                km = KMeans(n_clusters=k, random_state=42, n_init=5)
                labels = km.fit_predict(matrix)
                if len(set(labels)) < 2:
                    continue
                score = silhouette_score(matrix, labels, sample_size=min(500, matrix.shape[0]))
                if score > best_score:
                    best_score, best_k = score, k
            except Exception:
                pass
        return best_k

    def _label_cluster(self, top_terms: list[str]) -> str:
        if not top_terms:
            return "General"
        # Capitalise first term, append second if available
        label = top_terms[0].title()
        if len(top_terms) > 1:
            label += f" & {top_terms[1].title()}"
        return label
