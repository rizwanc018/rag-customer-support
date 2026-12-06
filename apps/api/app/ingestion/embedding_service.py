from collections.abc import Sequence

import numpy as np
from sentence_transformers import SentenceTransformer

from app.exceptions.embedding import EmbeddingError

MODEL_NAME = "BAAI/bge-base-en-v1.5"
EMBEDDING_DIMENSION = 768

QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


class EmbeddingService:
    def __init__(
        self,
        model_name: str = MODEL_NAME,
        batch_size: int = 8,
    ) -> None:
        self.model = SentenceTransformer(
            model_name,
            device="cpu",
        )

        self.batch_size = batch_size
        self.dimension = self.model.get_embedding_dimension()

        if self.dimension != EMBEDDING_DIMENSION:
            raise ValueError(
                f"Expected {EMBEDDING_DIMENSION} dimensions, got {self.dimension}"
            )

    def embed_documents(
        self,
        texts: Sequence[str],
    ) -> list[list[float]]:
        if not texts:
            return []

        if any(not text.strip() for text in texts):
            raise ValueError("Document texts cannot be empty")

        embeddings = self.model.encode(
            list(texts),
            batch_size=self.batch_size,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )

        return self._validate_embeddings(embeddings, len(texts))

    def embed_query(self, query: str) -> list[float]:
        if not query.strip():
            raise ValueError("Query cannot be empty")

        query_text = QUERY_PREFIX + query

        try:
            embeddings = self.model.encode(
                [query_text],
                normalize_embeddings=True,
                convert_to_numpy=True,
                show_progress_bar=False,
            )

        except RuntimeError as exc:
            raise EmbeddingError("Query embedding generation failed.") from exc

        return self._validate_embeddings(embeddings, 1)[0]

    def _validate_embeddings(
        self,
        embeddings: np.ndarray,
        expected_count: int,
    ) -> list[list[float]]:
        if embeddings.shape != (expected_count, self.dimension):
            raise ValueError(f"Unexpected embedding shape: {embeddings.shape}")

        if not np.isfinite(embeddings).all():
            raise ValueError("Embeddings contain non-finite values")

        return embeddings.tolist()
