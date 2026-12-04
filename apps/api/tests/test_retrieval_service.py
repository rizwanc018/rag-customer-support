import asyncio
import pathlib
import sys

from app.ingestion.knowledge_repository import get_active_product_prices

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from app.db.lancedb_client import create_lancedb_connection, get_knowledge_table
from app.db.supabase import create_supabase_client
from app.ingestion.embedding_service import EmbeddingService
from app.retrieval.context_builder import build_context, filter_active_products
from app.retrieval.retrieval_service import RetrievalService


async def main() -> None:
    db = create_lancedb_connection()
    embedding_service = EmbeddingService()
    knowledge_table = get_knowledge_table(db)

    retrieval_service = RetrievalService(
        embedding_service=embedding_service,
        knowledge_table=knowledge_table,
    )

    results = retrieval_service.retrieve(
        "comfortable running shoes",
        top_k=2,
        filters={"gender": "Men"},
    )

    # results = retrieval_service.retrieve(
    #     "what is return policy",
    # )

    supabase = await create_supabase_client()

    try:
        filtered_results = await filter_active_products(supabase, results)
        # print(filtered_results)
        context = await build_context(
            filtered_results, supabase=supabase, include_prices=False
        )
        # print(context)
        print(context["context_text"])
        print(context["sources"])

    finally:
        await supabase.postgrest.aclose()
    # prices = await get_active_product_prices(
    #     supabase,
    #     [
    #         "59d8f7f1-39bd-4ed3-b4c7-924f4ad7d441",
    #         "ec5d01e6-9bfd-47c2-9831-faba65ff0ef9",
    #     ],
    # )

    # print(prices)


if __name__ == "__main__":
    asyncio.run(main())
