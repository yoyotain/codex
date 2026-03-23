from __future__ import annotations

import math
from collections import Counter


class EmbeddingModel:
    """Local embedding model with an optional sentence-transformers backend.

    If sentence-transformers is installed, it will be used automatically.
    Otherwise, a lightweight hashed bag-of-words embedding is used.
    """

    def __init__(self, dimensions: int = 384) -> None:
        self.dimensions = dimensions
        self._st_model = None
        try:
            from sentence_transformers import SentenceTransformer

            self._st_model = SentenceTransformer("all-MiniLM-L6-v2")
        except Exception:
            # Keep the fallback path dependency-free.
            self._st_model = None

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if self._st_model is not None:
            vectors = self._st_model.encode(texts, normalize_embeddings=True)
            return [vector.tolist() for vector in vectors]

        return [self._fallback_embed(text) for text in texts]

    def _fallback_embed(self, text: str) -> list[float]:
        tokens = [token.lower() for token in text.split() if token.strip()]
        if not tokens:
            return [0.0] * self.dimensions

        counts = Counter(tokens)
        vector = [0.0] * self.dimensions
        for token, count in counts.items():
            index = hash(token) % self.dimensions
            vector[index] += float(count)

        norm = math.sqrt(sum(value * value for value in vector))
        if norm == 0:
            return vector
        return [value / norm for value in vector]


def cosine_similarity(vector_a: list[float], vector_b: list[float]) -> float:
    if not vector_a or not vector_b or len(vector_a) != len(vector_b):
        return 0.0
    return sum(a * b for a, b in zip(vector_a, vector_b))
