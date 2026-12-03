import asyncio
from collections.abc import Mapping
from typing import Any

from app.retrieval.context_builder import build_context
from app.retrieval.retrieval_service import RetrievalService

from supabase import AsyncClient


class RAGService:
    def __init__(
        self,
        retrieval_service: RetrievalService,
        supabase: AsyncClient,
    ) -> None:
        self.retrieval_service = retrieval_service
        self.supabase = supabase

    async def retrieve_context(
        self,
        query: str,
        top_k: int = 5,
        filters: Mapping[str, str] | None = None,
        include_prices: bool = False,
    ) -> dict[str, Any]:

        retrieval_results = await asyncio.to_thread(
            self.retrieval_service.retrieve,
            query,
            top_k,
            filters,
        )

        context = await build_context(
            retrieval_results=retrieval_results,
            supabase=self.supabase,
            include_prices=include_prices,
        )

        return context
