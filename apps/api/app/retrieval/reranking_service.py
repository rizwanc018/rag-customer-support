from typing import Any

from sentence_transformers import CrossEncoder

RERANKING_MODEL_NAME = "cross-encoder/ms-marco-MiniLM-L6-v2"


class RerankingService:
    def __init__(self) -> None:
        self.model = CrossEncoder(
            RERANKING_MODEL_NAME,
            device="cpu",
            max_length=512,
        )

    def rerank(
        self,
        query: str,
        results: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:

        if not results:
            return []

        pairs = [(query, result["text"]) for result in results]

        scores = self.model.predict(
            pairs,
            batch_size=8,
            show_progress_bar=False,
        )

        reranked_results = [
            {
                **result,
                "rerank_score": float(score),
            }
            for result, score in zip(
                results,
                scores,
                strict=True,
            )
        ]

        return sorted(
            reranked_results,
            key=lambda result: result["rerank_score"],
            reverse=True,
        )
