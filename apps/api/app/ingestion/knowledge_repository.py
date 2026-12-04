from typing import Any, cast

from supabase import AsyncClient


async def get_active_products(supabase: AsyncClient) -> list[dict[str, Any]]:
    response = await (
        supabase.table("products")
        .select(
            "id, name, description, category, attributes, price_paise, is_active, updated_at"
        )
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
        .select(
            "id, name, description, category, attributes, price_paise, is_active, updated_at"
        )
        .eq("id", product_id)
        .maybe_single()
        .execute()
    )

    return cast(dict[str, Any], response.data) if response and response.data else None


async def get_faq_by_id(supabase: AsyncClient, faq_id: str) -> dict[str, Any] | None:
    response = await (
        supabase.table("faqs")
        .select("id, question, answer, category, is_active, updated_at")
        .eq("id", faq_id)
        .maybe_single()
        .execute()
    )

    return cast(dict[str, Any], response.data) if response and response.data else None


async def get_active_product_ids(
    supabase: AsyncClient,
    product_ids: list[str],
) -> set[str]:
    if not product_ids:
        return set()

    response = await (
        supabase.table("products")
        .select("id")
        .eq("is_active", True)
        .in_("id", product_ids)
        .execute()
    )
    products = cast(list[dict[str, Any]], response.data or [])

    return {str(product["id"]) for product in products}


async def get_active_product_prices(
    supabase: AsyncClient,
    product_ids: list[str],
) -> dict[str, int]:
    if not product_ids:
        return {}

    response = await (
        supabase.table("products")
        .select("id, price_paise")
        .eq("is_active", True)
        .in_("id", product_ids)
        .execute()
    )

    products = cast(list[dict[str, Any]], response.data or [])
    return {str(product["id"]): int(product["price_paise"]) for product in products}
