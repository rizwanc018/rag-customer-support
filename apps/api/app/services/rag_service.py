import asyncio
import logging
from collections.abc import Awaitable, Callable, Mapping, Sequence
from typing import Any

import mlflow
from app.config import settings
from app.exceptions.rag import RAGTimeoutError
from app.llm.history import trim_conversation_history
from app.llm.schemas.conversation_history import ConversationMessage
from app.llm.schemas.query_understanding import QueryUnderstanding
from app.llm.schemas.rag_response import RAGProduct, RAGResponse, RAGSource
from app.retrieval.context_builder import build_context
from app.retrieval.price_utils import rupees_to_paise
from app.retrieval.retrieval_service import RetrievalService
from app.services.answer_generation_service import AnswerGenerationService
from app.services.query_understanding_service import QueryUnderstandingService
from app.services.semantic_cache_service import SemanticCacheService
from pydantic import ValidationError
from redis.exceptions import RedisError

from supabase import AsyncClient

logger = logging.getLogger(__name__)

StatusCallback = Callable[[dict[str, Any]], Awaitable[None]]
ProductCallback = Callable[[RAGProduct], Awaitable[None]]


async def _emit_status(
    on_status: StatusCallback | None,
    stage: str,
    state: str,
    **extra: Any,
) -> None:
    if on_status is None:
        return

    await on_status({"stage": stage, "state": state, **extra})


class RAGService:
    def __init__(
        self,
        retrieval_service: RetrievalService,
        supabase: AsyncClient,
        query_understanding_service: QueryUnderstandingService,
        answer_generation_service: AnswerGenerationService,
        semantic_cache_service: SemanticCacheService | None = None,
    ) -> None:
        self.retrieval_service = retrieval_service
        self.supabase = supabase
        self.query_understanding_service = query_understanding_service
        self.answer_generation_service = answer_generation_service
        self.semantic_cache_service = semantic_cache_service

    async def retrieve_context(
        self,
        query: str,
        top_k: int = 5,
        filters: Mapping[str, str] | None = None,
        min_price_paise: int | None = None,
        max_price_paise: int | None = None,
    ) -> dict[str, Any]:

        with mlflow.start_span(
            name="retrieval",
            span_type="RETRIEVER",
        ) as span:
            span.set_inputs(
                {
                    "query": query,
                    "filters": dict(filters or {}),
                    "min_price_paise": min_price_paise,
                    "max_price_paise": max_price_paise,
                }
            )
            span.set_attributes(
                {
                    "top_k": top_k,
                    "filter_count": len(filters or {}),
                    "has_min_price": min_price_paise is not None,
                    "has_max_price": max_price_paise is not None,
                }
            )

            retrieval_results = await asyncio.to_thread(
                self.retrieval_service.retrieve,
                query,
                top_k,
                filters,
                min_price_paise,
                max_price_paise,
            )

            span.set_attribute(
                "retrieved_count",
                len(retrieval_results),
            )
            span.set_outputs(retrieval_results)

        with mlflow.start_span(
            name="context_construction",
            span_type="CHAIN",
        ) as span:
            context = await build_context(
                retrieval_results=retrieval_results,
                supabase=self.supabase,
            )
            span.set_outputs(context)

            span.set_attributes(
                {
                    "source_count": len(context["sources"]),
                    "context_length": len(context["context_text"]),
                    "is_empty": not bool(context["context_text"].strip()),
                }
            )

        return context

    async def _retrieve_product_context(
        self,
        understanding: QueryUnderstanding,
        top_k: int = 5,
    ) -> dict[str, Any]:

        if not understanding.search_query:
            raise ValueError("Product search query is missing")

        filters = understanding.metadata_filters.model_dump(
            exclude_none=True,
        )

        filters["source_type"] = "product"

        return await self.retrieve_context(
            query=understanding.search_query,
            top_k=top_k,
            filters=filters,
            min_price_paise=rupees_to_paise(understanding.min_price_rupees),
            max_price_paise=rupees_to_paise(understanding.max_price_rupees),
        )

    def _handle_empty_context(
        self,
        understanding: QueryUnderstanding,
    ) -> RAGResponse:

        if understanding.intent == "product_search":
            return RAGResponse(
                intent=understanding.intent,
                answer=(
                    "I couldn't find any products matching your request. "
                    "Would you like to try different search criteria?"
                ),
            )

        return RAGResponse(
            intent=understanding.intent,
            answer=(
                "I couldn't find enough information to answer your question. "
                "A human support agent may be able to help."
            ),
            needs_human_handoff=True,
            handoff_reason="No relevant store knowledge was retrieved.",
        )

    async def _process_message(
        self,
        customer_message: str,
        top_k: int = 5,
        *,
        conversation_history: Sequence[ConversationMessage] = (),
        on_token: Callable[[str], Awaitable[None]] | None = None,
        on_status: StatusCallback | None = None,
        on_product: ProductCallback | None = None,
    ) -> RAGResponse:

        await _emit_status(on_status, "understanding", "started")

        with mlflow.start_span(
            name="query_understanding",
            span_type="LLM",
        ) as span:
            span.set_inputs(
                {
                    "customer_message": customer_message,
                    "conversation_history": [
                        message.model_dump(mode="json")
                        for message in conversation_history
                    ],
                }
            )
            understanding = await self.query_understanding_service.understand(
                customer_message=customer_message,
                conversation_history=conversation_history,
            )
            span.set_outputs(understanding.model_dump(mode="json"))

            span.set_attributes(
                {
                    "intent": understanding.intent,
                    "has_search_query": bool(understanding.search_query),
                    "has_clarification_question": bool(
                        understanding.clarification_question
                    ),
                }
            )

        await _emit_status(
            on_status,
            "understanding",
            "done",
            intent=understanding.intent,
            search_query=understanding.search_query,
        )

        if understanding.intent == "clarification":
            return RAGResponse(
                intent=understanding.intent,
                answer=(
                    understanding.clarification_question
                    or "Could you please provide more details?"
                ),
            )

        if understanding.intent == "human_handoff":
            return RAGResponse(
                intent=understanding.intent,
                answer=(
                    "I'll connect you with a human support agent. "
                    "Please wait for our customer support agent to join this chat."
                ),
                needs_human_handoff=True,
                handoff_reason="Customer explicitly requested human assistance.",
            )

        if understanding.intent == "out_of_scope":
            return RAGResponse(
                intent=understanding.intent,
                answer=(
                    "I can help you with our products and store-related "
                    "questions. How can I assist you?"
                ),
            )

        cache = self.semantic_cache_service
        search_query = understanding.search_query
        cache_version: str | None = None
        cached_response: RAGResponse | None = None
        cache_embedding: bytes | None = None

        with mlflow.start_span(name="semantic_cache_lookup", span_type="CHAIN") as span:
            if (
                cache is not None
                and search_query
                and self._can_use_cache(understanding, conversation_history)
            ):
                try:
                    cache_version = await cache.get_version()
                    cache_embedding = await cache.embed_query(search_query)

                    cached_response = await cache.lookup(
                        query=search_query,
                        intent=understanding.intent,
                        version=cache_version,
                        distance_threshold=settings.SEMANTIC_CACHE_DISTANCE_THRESHOLD,
                        embedding=cache_embedding,
                    )
                    span.set_attribute(
                        "cache_status", "hit" if cached_response is not None else "miss"
                    )
                except (RedisError, ValidationError):
                    logger.exception("Semantic cache lookup failed")
                    cache_version = None
                    cached_response = None
                    span.set_attribute("cache_status", "error")
            else:
                span.set_attribute("cache_status", "bypass")

        if cached_response is not None:
            if on_token is not None:
                await on_token(cached_response.answer)
            return cached_response

        await _emit_status(on_status, "retrieving", "started")

        if understanding.intent == "product_search":
            context = await self._retrieve_product_context(
                understanding,
                top_k=top_k,
            )

        elif understanding.intent == "faq":
            if not understanding.search_query:
                raise ValueError("FAQ search query is missing")

            context = await self.retrieve_context(
                query=understanding.search_query,
                top_k=top_k,
                filters={"source_type": "faq"},
            )

        else:
            raise ValueError(f"Unsupported intent: {understanding.intent}")

        await _emit_status(
            on_status,
            "retrieving",
            "done",
            count=len(context["sources"]),
        )

        if not context["context_text"].strip():
            return self._handle_empty_context(understanding)

        await _emit_status(on_status, "generating", "started")

        response = await self._generate_grounded_answer(
            customer_message=customer_message,
            understanding=understanding,
            context=context,
            conversation_history=conversation_history,
            on_token=on_token,
            on_product=on_product,
        )

        with mlflow.start_span(name="semantic_cache_store", span_type="CHAIN") as span:
            if (
                cache is not None
                and search_query
                and cache_version is not None
                and self._can_use_cache(understanding, conversation_history)
                and self._can_store_response(response)
            ):
                try:
                    key = await cache.store(
                        query=search_query,
                        response=response,
                        version=cache_version,
                        embedding=cache_embedding,
                    )
                    span.set_attribute(
                        "store_status", "stored" if key is not None else "rejected"
                    )
                except RedisError:
                    logger.exception("Semantic cache storage failed")
            else:
                span.set_attribute("store_status", "skipped")

        return response

    async def _generate_grounded_answer(
        self,
        customer_message: str,
        understanding: QueryUnderstanding,
        context: dict[str, Any],
        *,
        conversation_history: Sequence[ConversationMessage] = (),
        on_token: Callable[[str], Awaitable[None]] | None = None,
        on_product: ProductCallback | None = None,
    ) -> RAGResponse:

        allowed_references = [source["reference"] for source in context["sources"]]
        product_cards: Mapping[str, Mapping[str, Any]] = context.get("products", {})
        streamed_product_ids: set[str] = set()

        async def on_reference(reference: str) -> None:
            """Send a product's card as soon as the model cites it."""

            card = product_cards.get(reference)
            if on_product is None or card is None:
                return

            if str(card["id"]) in streamed_product_ids:
                return

            streamed_product_ids.add(str(card["id"]))
            await on_product(RAGProduct.model_validate(card))

        with mlflow.start_span(
            name="answer_generation",
            span_type="LLM",
        ) as span:
            span.set_inputs(
                {
                    "customer_message": customer_message,
                    "context_text": context["context_text"],
                    "allowed_references": allowed_references,
                }
            )
            span.set_attributes(
                {
                    "allowed_source_count": len(allowed_references),
                    "context_length": len(context["context_text"]),
                }
            )

            generated_answer = await self.answer_generation_service.generate(
                customer_message=customer_message,
                context_text=context["context_text"],
                allowed_references=allowed_references,
                conversation_history=conversation_history,
                on_token=on_token,
                on_reference=on_reference if on_product is not None else None,
            )
            span.set_outputs(generated_answer.model_dump(mode="json"))

            span.set_attributes(
                {
                    "answer_length": len(generated_answer.answer),
                    "referenced_source_count": len(
                        set(generated_answer.source_references)
                    ),
                    "needs_human_handoff": generated_answer.needs_human_handoff,
                }
            )

        used_references = set(generated_answer.source_references)

        sources = [
            RAGSource.model_validate(source)
            for source in context["sources"]
            if source["reference"] in used_references
        ]

        return RAGResponse(
            intent=understanding.intent,
            answer=generated_answer.answer,
            sources=sources,
            products=self._cited_products(
                generated_answer.source_references, product_cards
            ),
            needs_human_handoff=generated_answer.needs_human_handoff,
            handoff_reason=generated_answer.handoff_reason,
        )

    def _can_use_cache(
        self,
        understanding: QueryUnderstanding,
        conversation_history: Sequence[ConversationMessage],
    ) -> bool:
        return (
            self.semantic_cache_service is not None
            and understanding.intent == "faq"
            and bool(understanding.search_query)
            and not conversation_history
        )

    def _can_store_response(self, response: RAGResponse) -> bool:
        return (
            response.intent == "faq"
            and not response.needs_human_handoff
            and bool(response.sources)
            and all(source.source_type == "faq" for source in response.sources)
            and not response.products
        )

    async def process_message(
        self,
        customer_message: str,
        top_k: int = 5,
        *,
        conversation_history: Sequence[ConversationMessage] = (),
        on_token: Callable[[str], Awaitable[None]] | None = None,
        on_status: StatusCallback | None = None,
        on_product: ProductCallback | None = None,
    ) -> RAGResponse:

        with mlflow.start_span(
            name="RAGService.process_message", span_type="CHAIN"
        ) as span:
            span.set_inputs({"customer_message": customer_message})
            span.set_attributes(
                {
                    "top_k": top_k,
                    "history_message_count": len(conversation_history),
                }
            )

            deadline = asyncio.timeout(settings.RAG_TIMEOUT_SECONDS)

            try:
                async with deadline:
                    history = trim_conversation_history(
                        messages=conversation_history,
                        max_messages=settings.RAG_HISTORY_MAX_MESSAGES,
                        max_tokens=settings.RAG_HISTORY_MAX_TOKENS,
                    )

                    response = await self._process_message(
                        customer_message=customer_message,
                        top_k=top_k,
                        conversation_history=history,
                        on_token=on_token,
                        on_status=on_status,
                        on_product=on_product,
                    )

                    span.set_outputs(response.model_dump(mode="json"))
                    span.set_attributes(
                        {
                            "intent": response.intent,
                            "source_count": len(response.sources),
                            "needs_human_handoff": response.needs_human_handoff,
                            "trimmed_history_message_count": len(history),
                        }
                    )

                    return response

            except TimeoutError as exc:
                if not deadline.expired():
                    raise

                raise RAGTimeoutError(
                    "RAG pipeline exceeded its processing deadline."
                ) from exc

    @staticmethod
    def _cited_products(
        references: Sequence[str],
        product_cards: Mapping[str, Mapping[str, Any]],
    ) -> list[RAGProduct]:
        """Cards for the cited products, one per product, in the order the model
        cited them: the same order the cards were streamed in."""

        products: dict[str, RAGProduct] = {}

        for reference in references:
            card = product_cards.get(reference)
            if card is not None and str(card["id"]) not in products:
                products[str(card["id"])] = RAGProduct.model_validate(card)

        return list(products.values())
