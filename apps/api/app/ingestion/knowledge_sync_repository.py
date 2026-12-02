import random
from datetime import UTC, datetime, timedelta
from typing import Any, cast

from supabase import AsyncClient


async def claim_pending_jobs(
    supabase: AsyncClient, batch_size: int = 10
) -> list[dict[str, Any]]:
    response = await supabase.rpc(
        "claim_knowledge_sync", {"p_batch_size": batch_size}
    ).execute()

    return cast(list[dict[str, Any]], response.data or [])


async def recover_stale_jobs(
    supabase: AsyncClient,
) -> int:
    response = await supabase.rpc(
        "recover_stale_knowledge_jobs",
    ).execute()

    return cast(int, response.data or 0)


async def mark_indexed(supabase: AsyncClient, job: dict[str, Any]) -> bool:
    response = await (
        supabase.table("knowledge_sync")
        .update(
            {
                "status": "indexed",
                "last_synced_at": datetime.now(UTC).isoformat(),
                "processing_started_at": None,
                "last_error": None,
                "next_retry_at": None,
            }
        )
        .eq("id", job["id"])
        .eq("status", "processing")
        .eq("source_updated_at", job["source_updated_at"])
        .select("id")
        .execute()
    )

    return bool(response.data)


async def mark_failed(
    supabase: AsyncClient,
    job: dict[str, Any],
    error: str,
    permanent: bool = False,
) -> bool:
    attempts = max(1, job["attempts"])
    max_attempts = job.get("max_attempts", 5)

    if permanent or attempts >= max_attempts:
        status = "failed"
        next_retry_at = None

    else:
        base_delay = min(
            30 * (2 ** (attempts - 1)),
            3600,
        )

        jitter = random.uniform(0, base_delay * 0.2)
        delay = base_delay + jitter

        next_retry_at = (datetime.now(UTC) + timedelta(seconds=delay)).isoformat()

        status = "pending"

    response = await (
        supabase.table("knowledge_sync")
        .update(
            {
                "status": status,
                "last_error": error[:2000],
                "processing_started_at": None,
                "next_retry_at": next_retry_at,
            }
        )
        .eq("id", job["id"])
        .eq("status", "processing")
        .eq("source_updated_at", job["source_updated_at"])
        .select("id")
        .execute()
    )

    return bool(response.data)
