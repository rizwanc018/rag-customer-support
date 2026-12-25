import asyncio
import logging
from typing import Any

from app.ingestion.exceptions import PermanentKnowledgeSyncError
from app.ingestion.knowledge_indexer import (
    build_knowledge_records,
    delete_knowledge_record,
    upsert_knowledge_records,
)
from app.ingestion.knowledge_repository import get_faq_by_id, get_product_by_id
from app.ingestion.knowledge_sync_repository import (
    claim_pending_jobs,
    mark_failed,
    mark_indexed,
    recover_stale_jobs,
)
from app.services.semantic_cache_service import SemanticCacheService
from supabase import AsyncClient

logger = logging.getLogger(__name__)


class KnowledgeSyncProcessor:
    def __init__(
        self,
        supabase: AsyncClient,
        knowledge_table: Any,
        embedding_service: Any,
        semantic_cache_service: SemanticCacheService | None = None,
    ):
        self.supabase = supabase
        self.knowledge_table = knowledge_table
        self.embedding_service = embedding_service
        self.semantic_cache_service = semantic_cache_service

    async def run_once(self, batch_size: int = 10) -> int:
        recovered = await recover_stale_jobs(self.supabase)

        if recovered:
            logger.warning(
                "Recovered %s stale knowledge sync jobs",
                recovered,
            )

        jobs = await claim_pending_jobs(
            self.supabase,
            batch_size=batch_size,
        )

        processed = 0

        for job in jobs:
            try:
                await self._process_job(job)

            except PermanentKnowledgeSyncError as exc:
                logger.error(
                    "Permanent knowledge sync failure: job_id=%s error=%s",
                    job["id"],
                    exc,
                )

                await self._handle_failure(
                    job,
                    str(exc),
                    permanent=True,
                )

            except Exception:
                logger.exception(
                    "Knowledge sync failed: job_id=%s",
                    job["id"],
                )

                await self._handle_failure(
                    job,
                    "Knowledge synchronization failed. Check worker logs.",
                    permanent=False,
                )

            else:
                processed += 1

        return processed

    async def _process_job(self, job: dict[str, Any]) -> None:
        source_type = job["source_type"]
        source_id = job["source_id"]
        operation = job["operation"]

        record_id = f"{source_type}:{source_id}"

        if operation == "delete":
            await asyncio.to_thread(
                delete_knowledge_record,
                self.knowledge_table,
                record_id,
            )

        elif operation == "upsert":
            source = await self._get_source(
                source_type,
                source_id,
            )

            if source is None or not source["is_active"]:
                await asyncio.to_thread(
                    delete_knowledge_record,
                    self.knowledge_table,
                    record_id,
                )
            else:
                await self._index_source(source_type, source)

        else:
            raise PermanentKnowledgeSyncError(f"Unsupported operation: {operation}")

        if source_type == "faq" and self.semantic_cache_service is not None:
            version = await self.semantic_cache_service.rotate_version()
            # deleted = await self.semantic_cache_service.invalidate_all()

            logger.info("Semantic cache invalidated: deleted=%s", version)

        updated = await mark_indexed(
            self.supabase,
            job,
        )

        if not updated:
            logger.warning(
                "Source changed during processing; another sync is required: "
                "job_id=%s source_id=%s",
                job["id"],
                source_id,
            )

    async def _get_source(
        self,
        source_type: str,
        source_id: str,
    ) -> dict[str, Any] | None:

        if source_type == "product":
            return await get_product_by_id(
                self.supabase,
                source_id,
            )

        if source_type == "faq":
            return await get_faq_by_id(
                self.supabase,
                source_id,
            )

        raise PermanentKnowledgeSyncError(f"Unsupported source type: {source_type}")

    async def _index_source(
        self,
        source_type: str,
        source: dict[str, Any],
    ) -> None:

        products = [source] if source_type == "product" else []
        faqs = [source] if source_type == "faq" else []

        records = await asyncio.to_thread(
            build_knowledge_records,
            products,
            faqs,
            self.embedding_service,
        )

        for record in records:
            if len(record["vector"]) != 768:
                raise PermanentKnowledgeSyncError(
                    f"Invalid embedding dimension for {record['id']}"
                )

        await asyncio.to_thread(
            upsert_knowledge_records,
            self.knowledge_table,
            records,
        )

    async def _handle_failure(
        self,
        job: dict[str, Any],
        error: str,
        permanent: bool,
    ) -> None:
        try:
            updated = await mark_failed(
                self.supabase,
                job,
                error,
                permanent=permanent,
            )

            if not updated:
                logger.warning(
                    "Could not update failure status: job_id=%s",
                    job["id"],
                )

        except Exception:
            logger.exception(
                "Failed to persist job failure: job_id=%s",
                job["id"],
            )
