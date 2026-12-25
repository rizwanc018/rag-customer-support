import asyncio

from app.config import settings
from app.db.lancedb_client import create_lancedb_connection, get_knowledge_table
from app.db.redis_client import create_redis_client
from app.db.supabase import create_supabase_client
from app.ingestion.embedding_service import EmbeddingService
from app.ingestion.knowlede_sync_processor import KnowledgeSyncProcessor
from app.services.semantic_cache_service import SemanticCacheService


async def main() -> None:
    supabase = await create_supabase_client()
    redis_client = None

    try:
        print(f"Supabase client created ({settings.APP_ENV})")

        db = create_lancedb_connection()
        knowledge_table = get_knowledge_table(db)
        print(
            f"Opened LanceDB table '{knowledge_table.name}' "
            f"({knowledge_table.count_rows()} rows)"
        )

        embedding_service = EmbeddingService()

        semantic_cache_service = None

        if settings.SEMANTIC_CACHE_ENABLED:
            redis_client = create_redis_client()

            semantic_cache_service = SemanticCacheService(
                redis=redis_client,
                embedding_service=embedding_service,
                ttl_seconds=settings.SEMANTIC_CACHE_TTL_SECONDS,
            )

        processor = KnowledgeSyncProcessor(
            supabase=supabase,
            knowledge_table=knowledge_table,
            embedding_service=embedding_service,
            semantic_cache_service=semantic_cache_service,
        )
        print("Knowledge sync processor ready")

        processed = await processor.run_once(batch_size=10)
        print(f"Processed {processed} knowledge sync job(s)")
        print(
            f"LanceDB table '{knowledge_table.name}' now has "
            f"{knowledge_table.count_rows()} rows"
        )
    finally:
        if redis_client is not None:
            await redis_client.aclose()
        await supabase.remove_all_channels()
        await supabase.postgrest.aclose()


if __name__ == "__main__":
    asyncio.run(main())
