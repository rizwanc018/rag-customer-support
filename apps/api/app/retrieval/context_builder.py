from typing import Any

from app.ingestion.knowledge_repository import get_active_product_ids

from supabase import AsyncClient


async def filter_active_products(
    supabase: AsyncClient,
    retrieval_results: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    product_ids = [
        result["source_id"]
        for result in retrieval_results
        if result["source_type"] == "product"
    ]

    if not product_ids:
        return retrieval_results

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

    context_blocks = []
    sources = []

    for index, result in enumerate(active_results, start=1):
        reference = f"S{index}"
        content = result["text"]

        if include_prices and result["source_type"] == "product":
            price_paise = result.get("price_paise")

            if price_paise is not None:
                price_text = f"₹{price_paise // 100:,.0f}.{price_paise % 100:02d}"
                content += f"\nListed price: {price_text}"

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
