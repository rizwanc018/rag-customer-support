import asyncio
from typing import cast
from uuid import uuid4

import numpy as np
from app.db.semantic_cache_index import INDEX_NAME, KEY_PREFIX
from app.ingestion.embedding_service import EmbeddingService
from app.llm.schemas.query_understanding import QueryIntent
from app.llm.schemas.rag_response import RAGResponse
from redis import WatchError
from redis.asyncio import Redis
from redis.commands.search.query import Query
from redis.commands.search.result import Result

CACHE_VERSION_KEY = "semantic_cache_version"


class SemanticCacheService:
    def __init__(
        self, redis: Redis, embedding_service: EmbeddingService, ttl_seconds: int = 3600
    ) -> None:
        self.redis = redis
        self.embedding_service = embedding_service
        self.ttl_seconds = ttl_seconds

    async def embed_query(self, query: str) -> bytes:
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
        version: str,
        *,
        embedding: bytes | None = None,
    ) -> str | None:

        if embedding is None:
            embedding = await self.embed_query(query)

        key = f"{KEY_PREFIX}{uuid4()}"

        try:
            async with self.redis.pipeline(transaction=True) as pipe:
                await pipe.watch(CACHE_VERSION_KEY)
                current_version = await pipe.get(CACHE_VERSION_KEY)

                if isinstance(current_version, bytes):
                    current_version = current_version.decode("utf-8")

                if current_version != version:
                    return None

                pipe.multi()

                pipe.hset(
                    key,
                    mapping={
                        "query": query,
                        "embedding": embedding,
                        "intent": response.intent,
                        "response": response.model_dump_json(),
                        "version": version,
                    },
                )

                pipe.expire(key, self.ttl_seconds)

                await pipe.execute()

            return key
        except WatchError:
            return None

    async def lookup(
        self,
        query: str,
        intent: QueryIntent,
        version: str,
        distance_threshold: float = 0.1,
        *,
        embedding: bytes | None = None,
    ) -> RAGResponse | None:
        if embedding is None:
            embedding = await self.embed_query(query)

        search_query = (
            Query(
                f"(@intent:{{{intent}}} @version:{{{version}}})=>[KNN 1 @embedding $vector AS distance]"
            )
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

        if await self.get_version() != version:
            return None

        document = results.docs[0]
        distance = float(document.distance)

        if distance > distance_threshold:
            return None

        return RAGResponse.model_validate_json(document.response)

    async def invalidate_all(self) -> int:
        deleted = 0

        async for key in self.redis.scan_iter(match=f"{KEY_PREFIX}*"):
            deleted += await self.redis.unlink(key)

        return deleted

    async def get_version(self) -> str:
        while True:
            version = await self.redis.get(CACHE_VERSION_KEY)

            if version is not None:
                if isinstance(version, bytes):
                    return version.decode("utf-8")

                if isinstance(version, str):
                    return version

            new_version = uuid4().hex

            if await self.redis.set(
                CACHE_VERSION_KEY,
                new_version,
                nx=True,
            ):
                return new_version

    async def rotate_version(self) -> str:
        new_version = uuid4().hex

        await self.redis.set(
            CACHE_VERSION_KEY,
            new_version,
        )

        return new_version
