import asyncio
from collections.abc import Mapping, Sequence
from typing import Any

from app.config import settings
from app.exceptions.rag import RAGTimeoutError
from app.llm.history import trim_conversation_history
from app.llm.schemas.conversation_history import ConversationMessage
from app.llm.schemas.query_understanding import QueryUnderstanding
from app.llm.schemas.rag_response import RAGResponse, RAGSource
from app.retrieval.context_builder import build_context
from app.retrieval.price_utils import rupees_to_paise
from app.retrieval.retrieval_service import RetrievalService
from app.services.answer_generation_service import AnswerGenerationService
from app.services.query_understanding_service import QueryUnderstandingService

from supabase import AsyncClient


class RAGService:
    def __init__(
        self,
        retrieval_service: RetrievalService,
        supabase: AsyncClient,
        query_understanding_service: QueryUnderstandingService,
        answer_generation_service: AnswerGenerationService,
    ) -> None:
        self.retrieval_service = retrieval_service
        self.supabase = supabase
        self.query_understanding_service = query_understanding_service
        self.answer_generation_service = answer_generation_service

    async def retrieve_context(
        self,
        query: str,
        top_k: int = 5,
        filters: Mapping[str, str] | None = None,
        min_price_paise: int | None = None,
        max_price_paise: int | None = None,
    ) -> dict[str, Any]:

        retrieval_results = await asyncio.to_thread(
            self.retrieval_service.retrieve,
            query,
            top_k,
            filters,
            min_price_paise,
            max_price_paise,
        )

        context = await build_context(
            retrieval_results=retrieval_results,
            supabase=self.supabase,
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
    ) -> RAGResponse:

        understanding = await self.query_understanding_service.understand(
            customer_message=customer_message,
            conversation_history=conversation_history,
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
                # answer="Our customer service agent will contact you soon",
                answer=(
                    "I've requested a human support agent for you. "
                    "They'll reply here in this chat. "
                    "Feel free to add any details in the meantime."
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

        if not context["context_text"].strip():
            return self._handle_empty_context(understanding)

        return await self._generate_grounded_answer(
            customer_message=customer_message,
            understanding=understanding,
            context=context,
            conversation_history=conversation_history,
        )

    async def _generate_grounded_answer(
        self,
        customer_message: str,
        understanding: QueryUnderstanding,
        context: dict[str, Any],
        *,
        conversation_history: Sequence[ConversationMessage] = (),
    ) -> RAGResponse:

        allowed_references = [source["reference"] for source in context["sources"]]

        generated_answer = await self.answer_generation_service.generate(
            customer_message=customer_message,
            context_text=context["context_text"],
            allowed_references=allowed_references,
            conversation_history=conversation_history,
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
            needs_human_handoff=generated_answer.needs_human_handoff,
            handoff_reason=generated_answer.handoff_reason,
        )

    async def process_message(
        self,
        customer_message: str,
        top_k: int = 5,
        *,
        conversation_history: Sequence[ConversationMessage] = (),
    ) -> RAGResponse:

        deadline = asyncio.timeout(settings.RAG_TIMEOUT_SECONDS)

        try:
            async with deadline:
                history = trim_conversation_history(
                    messages=conversation_history,
                    max_messages=settings.RAG_HISTORY_MAX_MESSAGES,
                    max_tokens=settings.RAG_HISTORY_MAX_TOKENS,
                )

                return await self._process_message(
                    customer_message=customer_message,
                    top_k=top_k,
                    conversation_history=history,
                )

        except TimeoutError as exc:
            if not deadline.expired():
                raise

            raise RAGTimeoutError(
                "RAG pipeline exceeded its processing deadline."
            ) from exc
