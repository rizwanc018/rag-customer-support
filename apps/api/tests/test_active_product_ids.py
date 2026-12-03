"""Integration test for get_active_product_ids (read-only, uses real Supabase)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import asyncio
from uuid import uuid4

from app.db.supabase import create_supabase_client
from app.ingestion.knowledge_repository import (
    get_active_product_ids,
    get_active_products,
)


def test_get_active_product_ids() -> None:
    async def run() -> None:
        supabase = await create_supabase_client()

        try:
            ids = [str(p["id"]) for p in await get_active_products(supabase)][:3]
            # An unknown ID must not be returned.
            products = await get_active_product_ids(supabase, [*ids, str(uuid4())])
            print(products)
            assert products == set(ids)
        finally:
            await supabase.postgrest.aclose()

    asyncio.run(run())


if __name__ == "__main__":
    test_get_active_product_ids()
