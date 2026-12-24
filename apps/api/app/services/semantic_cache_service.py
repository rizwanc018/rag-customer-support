import asyncio
from typing import cast
from uuid import uuid4

import numpy as np
from app.db.semantic_cache_index import INDEX_NAME, KEY_PREFIX
from app.ingestion.embedding_service import EmbeddingService
from app.llm.schemas.query_understanding import QueryIntent
from app.llm.schemas.rag_response import RAGResponse
from redis.asyncio import Redis
from redis.commands.search.query import Query
from redis.commands.search.result import Result


class SemanticCacheService:
    def __init__(
        self, redis: Redis, embedding_service: EmbeddingService, ttl_seconds: int = 3600
    ) -> None:
        self.redis = redis
        self.embedding_service = embedding_service
        self.ttl_seconds = ttl_seconds

    async def _embed(self, query: str) -> bytes:
        embeddings = await asyncio.to_thread(
            self.embedding_service.embed_documents,
            [query],
        )

        return np.asarray(
            embeddings[0],
            dtype=np.float32,
        ).tobytes()

    async def store(
        self,
        query: str,
        response: RAGResponse,
    ) -> str:
        embedding = await self._embed(query)

        key = f"{KEY_PREFIX}{uuid4()}"

        async with self.redis.pipeline(transaction=True) as pipe:
            pipe.hset(
                key,
                mapping={
                    "query": query,
                    "embedding": embedding,
                    "intent": response.intent,
                    "response": response.model_dump_json(),
                },
            )

            pipe.expire(key, self.ttl_seconds)

            await pipe.execute()

        return key

    async def lookup(
        self,
        query: str,
        intent: QueryIntent,
        distance_threshold: float = 0.1,
    ) -> RAGResponse | None:
        embedding = await self._embed(query)

        search_query = (
            Query(f"(@intent:{{{intent}}})=>[KNN 1 @embedding $vector AS distance]")
            .sort_by("distance")
            .return_fields("response", "distance")
            .dialect(2)
        )

        results = cast(
            Result,
            await self.redis.ft(INDEX_NAME).search(
                search_query,
                query_params={"vector": embedding},
            ),
        )

        if not results.docs:
            return None

        document = results.docs[0]
        distance = float(document.distance)
        print(f"Cosine distance: {distance:.4f}")

        if distance > distance_threshold:
            return None

        return RAGResponse.model_validate_json(document.response)

    async def invalidate_all(self) -> int:
        deleted = 0

        async for key in self.redis.scan_iter(match=f"{KEY_PREFIX}*"):
            deleted += await self.redis.unlink(key)

        return deleted
