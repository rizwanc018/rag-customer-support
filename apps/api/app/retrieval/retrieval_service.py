from collections.abc import Mapping

from app.exceptions.embedding import EmbeddingError
from app.exceptions.rag import RetrievalError
from app.ingestion.embedding_service import EmbeddingService
from app.retrieval.result_formatter import format_retrieval_results
from app.retrieval.vector_search import search_knowledge


class RetrievalService:
    def __init__(
        self,
        embedding_service: EmbeddingService,
        knowledge_table,
    ) -> None:
        self.embedding_service = embedding_service
        self.knowledge_table = knowledge_table

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        filters: Mapping[str, str] | None = None,
        min_price_paise: int | None = None,
        max_price_paise: int | None = None,
    ) -> list[dict]:
        try:
            query_vector = self.embedding_service.embed_query(query)

        except EmbeddingError as exc:
            raise RetrievalError("Failed to generate query embedding.") from exc

        raw_results = search_knowledge(
            table=self.knowledge_table,
            query_vector=query_vector,
            top_k=top_k,
            filters=filters,
            min_price_paise=min_price_paise,
            max_price_paise=max_price_paise,
        )

        return format_retrieval_results(raw_results)
