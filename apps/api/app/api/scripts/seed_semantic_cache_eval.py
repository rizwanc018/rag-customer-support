import asyncio
import csv
from pathlib import Path
from uuid import UUID

from app.api.scripts.semantic_cache_eval_cases import FAQ_IDS
from app.db.semantic_cache_index import ensure_semantic_cache_index
from app.ingestion.embedding_service import EmbeddingService
from app.llm.schemas.rag_response import RAGResponse, RAGSource
from app.services.semantic_cache_service import SemanticCacheService
from redis.asyncio import Redis

CSV_PATH = Path(__file__).with_name("faqs_rows.csv")


async def main() -> None:
    redis = Redis.from_url(
        "redis://localhost:6380/0",
        decode_responses=False,
    )

    try:
        await ensure_semantic_cache_index(redis)

        cache = SemanticCacheService(
            redis=redis,
            embedding_service=EmbeddingService(),
            ttl_seconds=86400,
        )

        version = await cache.rotate_version()

        with CSV_PATH.open(encoding="utf-8", newline="") as file:
            faqs = list(csv.DictReader(file))

        stored = 0

        for faq in faqs:
            if faq["id"] not in FAQ_IDS.values():
                continue

            response = RAGResponse(
                intent="faq",
                answer=faq["answer"],
                sources=[
                    RAGSource(
                        reference="FAQ1",
                        source_id=UUID(faq["id"]),
                        source_type="faq",
                    )
                ],
            )

            key = await cache.store(
                query=faq["question"],
                response=response,
                version=version,
            )

            if key is not None:
                stored += 1

        print(f"Seeded {stored} FAQ responses")

    finally:
        await redis.aclose()


if __name__ == "__main__":
    asyncio.run(main())
