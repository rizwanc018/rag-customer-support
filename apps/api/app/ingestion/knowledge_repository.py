from typing import Any, cast

from supabase import AsyncClient


async def get_active_products(supabase: AsyncClient) -> list[dict[str, Any]]:
    response = await (
        supabase.table("products")
        .select("id, name, description, category, attributes, updated_at")
        .eq("is_active", True)
        .execute()
    )

    return cast(list[dict[str, Any]], response.data or [])


async def get_active_faqs(supabase: AsyncClient) -> list[dict[str, Any]]:
    response = await (
        supabase.table("faqs")
        .select("id, question, answer, category, updated_at")
        .eq("is_active", True)
        .execute()
    )

    return cast(list[dict[str, Any]], response.data or [])


async def get_product_by_id(
    supabase: AsyncClient, product_id: str
) -> dict[str, Any] | None:
    response = await (
        supabase.table("products")
        .select("id, name, description, category, attributes, is_active, updated_at")
        .eq("id", product_id)
        .maybe_single()
        .execute()
    )

    return cast(dict[str, Any], response.data) if response else None


async def get_faq_by_id(supabase: AsyncClient, faq_id: str) -> dict[str, Any] | None:
    response = await (
        supabase.table("faqs")
        .select("id, question, answer, category, is_active, updated_at")
        .eq("id", faq_id)
        .maybe_single()
        .execute()
    )

    return cast(dict[str, Any], response.data) if response else None
