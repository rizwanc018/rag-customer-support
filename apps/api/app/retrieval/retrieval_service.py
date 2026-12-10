from collections.abc import Mapping
from typing import Literal

import mlflow
from app.exceptions.embedding import EmbeddingError
from app.exceptions.rag import RetrievalError
from app.ingestion.embedding_service import EmbeddingService
from app.retrieval.reranking_service import RerankingService
from app.retrieval.result_formatter import format_retrieval_results
from app.retrieval.vector_search import (
    hybrid_search_knowledge,
    search_knowledge,
)


class RetrievalService:
    def __init__(
        self,
        embedding_service: EmbeddingService,
        knowledge_table,
        search_mode: Literal["vector", "hybrid"] = "hybrid",
        reranking_service: RerankingService | None = None,
        rerank_score_threshold: float | None = None,
    ) -> None:
        if search_mode not in ("vector", "hybrid"):
            raise ValueError("Unsupported search mode")

        self.embedding_service = embedding_service
        self.knowledge_table = knowledge_table
        self.search_mode = search_mode
        self.reranking_service = reranking_service
        self.rerank_score_threshold = rerank_score_threshold

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        filters: Mapping[str, str] | None = None,
        min_price_paise: int | None = None,
        max_price_paise: int | None = None,
    ) -> list[dict]:

        with mlflow.start_span(name="query_embedding", span_type="EMBEDDING") as span:
            try:
                query_vector = self.embedding_service.embed_query(query)

            except EmbeddingError as exc:
                raise RetrievalError("Failed to generate query embedding.") from exc

            span.set_attribute("embedding_dimension", len(query_vector))

        with mlflow.start_span(
            name=f"{self.search_mode}_search", span_type="RETRIEVER"
        ) as span:
            span.set_attribute("top_k", top_k)
            span.set_attribute("search_mode", self.search_mode)

            if self.search_mode == "hybrid":
                raw_results = hybrid_search_knowledge(
                    table=self.knowledge_table,
                    query_text=query,
                    query_vector=query_vector,
                    top_k=top_k,
                    filters=filters,
                    min_price_paise=min_price_paise,
                    max_price_paise=max_price_paise,
                )

            else:
                raw_results = search_knowledge(
                    table=self.knowledge_table,
                    query_vector=query_vector,
                    top_k=top_k,
                    filters=filters,
                    min_price_paise=min_price_paise,
                    max_price_paise=max_price_paise,
                )

            span.set_attribute("result_count", len(raw_results))
        results = format_retrieval_results(raw_results)

        if self.reranking_service is not None and results:
            with mlflow.start_span(
                name="cross_encoder_reranking", span_type="RERANKER"
            ) as span:
                span.set_attribute("candidate_count", len(results))

                try:
                    results = self.reranking_service.rerank(
                        query=query, results=results
                    )
                except (RuntimeError, ValueError) as exc:
                    raise RetrievalError("Cross-encoder reranking failed.") from exc

                span.set_attribute("result_count", len(results))
                span.set_outputs(results)

                if (
                    self.reranking_service is not None
                    and self.rerank_score_threshold is not None
                    and results
                ):
                    with mlflow.start_span(
                        name="relevance_filtering", span_type="CHAIN"
                    ) as span:
                        span.set_attribute("threshold", self.rerank_score_threshold)
                        span.set_attribute("candidate_count", len(results))

                        results = [
                            result
                            for result in results
                            if result["rerank_score"] >= self.rerank_score_threshold
                        ]

                        span.set_attribute("result_count", len(results))
                        span.set_outputs(results)

        return results
