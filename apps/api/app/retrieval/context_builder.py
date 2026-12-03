from typing import Any

from app.ingestion.knowledge_repository import (
    get_active_product_ids,
    get_active_product_prices,
)

from supabase import AsyncClient


async def filter_active_products(
    supabase,
    retrieval_results: list[dict],
) -> list[dict]:
    product_ids = [
        result["source_id"]
        for result in retrieval_results
        if result["source_type"] == "product"
    ]

    active_ids = await get_active_product_ids(
        supabase,
        product_ids,
    )

    return [
        result
        for result in retrieval_results
        if (result["source_type"] != "product" or result["source_id"] in active_ids)
    ]


async def build_context(
    retrieval_results: list[dict[str, Any]],
    supabase: AsyncClient,
    include_prices: bool = False,
) -> dict[str, Any]:

    active_results = await filter_active_products(
        supabase,
        retrieval_results,
    )

    product_ids = [
        result["source_id"]
        for result in active_results
        if result["source_type"] == "product"
    ]

    prices = {}

    if include_prices and product_ids:
        prices = await get_active_product_prices(
            supabase,
            product_ids,
        )

    context_blocks = []
    sources = []

    for index, result in enumerate(active_results, start=1):
        reference = f"S{index}"
        content = result["text"]

        if (
            include_prices
            and result["source_type"] == "product"
            and result["source_id"] in prices
        ):
            price_paise = prices[result["source_id"]]

            if price_paise is not None:
                price_text = f"₹{price_paise // 100:,.0f}.{price_paise % 100:02d}"
                content += f"\nCurrent price: {price_text}"

        context_blocks.append(
            f"[{reference}] {result['source_type'].upper()}\n{content}"
        )

        sources.append(
            {
                "reference": reference,
                "source_id": result["source_id"],
                "source_type": result["source_type"],
                "distance": result["distance"],
            }
        )

    return {
        "context_text": "\n\n".join(context_blocks),
        "sources": sources,
    }
