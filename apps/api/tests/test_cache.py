import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.redis_client import create_redis_client
from app.db.semantic_cache_index import ensure_semantic_cache_index
from app.ingestion.embedding_service import EmbeddingService
from app.llm.schemas.query_understanding import QueryIntent
from app.llm.schemas.rag_response import RAGResponse
from app.services.semantic_cache_service import SemanticCacheService

test_cases: list[tuple[str, QueryIntent]] = [
    ("Can I return an item after 30 days?", "faq"),
    ("Can I return a damaged product?", "faq"),
    ("Is return shipping free?", "faq"),
    ("What is your exchange policy?", "faq"),
    ("How long does a refund take?", "faq"),
    ("What are your product return rules?", "faq"),
    ("What is your return policy?", "faq"),
]


async def main() -> None:
    redis = create_redis_client()

    try:
        await ensure_semantic_cache_index(redis)

        cache = SemanticCacheService(
            redis=redis,
            embedding_service=EmbeddingService(),
            ttl_seconds=60,
        )

        key = await cache.store(
            query="What is your return policy?",
            response=RAGResponse(intent="faq", answer="Test return policy answer."),
        )

        try:
            for query, intent in test_cases:
                result = await cache.lookup(
                    query=query,
                    intent=intent,
                    distance_threshold=0.2,
                )

                print(f"Query: {query}")
                print(f"Intent: {intent}")
                print(f"Cache: {'HIT' if result else 'MISS'}")
                print(f"Result: {result}")
                print()
        finally:
            await redis.delete(key)
    finally:
        await redis.aclose()


if __name__ == "__main__":
    asyncio.run(main())
