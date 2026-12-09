import asyncio
import logging

import pyarrow as pa
from app.config import settings
from app.db.lancedb_client import create_lancedb_connection
from app.db.supabase import create_supabase_client
from app.ingestion.embedding_service import EmbeddingService
from app.ingestion.knowledge_indexer import build_knowledge_records
from app.ingestion.knowledge_repository import (
    get_active_faqs,
    get_active_products,
)
from app.ingestion.knowledge_schema import KNOWLEDGE_SCHEMA, KNOWLEDGE_TABLE_NAME

logger = logging.getLogger(__name__)


async def main() -> None:
    supabase = await create_supabase_client()

    try:
        print(f"Supabase client created ({settings.APP_ENV})")

        # 1. Fetch the canonical data from PostgreSQL.
        products = await get_active_products(supabase)
        faqs = await get_active_faqs(supabase)

        print(f"Fetched {len(products)} active products")
        print(f"Fetched {len(faqs)} active FAQs")

        if not products and not faqs:
            raise RuntimeError(
                "No active products or FAQs found. "
                "Refusing to replace the existing index."
            )

        # 2. Initialize the existing embedding model.
        print("Loading embedding model...")
        embedding_service = await asyncio.to_thread(EmbeddingService)

        # 3. Build records and generate embeddings.
        print("Building knowledge records and generating embeddings...")

        records = await asyncio.to_thread(
            build_knowledge_records,
            products,
            faqs,
            embedding_service,
        )

        # Verify synchronized price metadata.
        product_prices = {
            str(product["id"]): product.get("price_paise") for product in products
        }

        for record in records:
            if record["source_type"] == "product":
                expected_price = product_prices[record["source_id"]]

                if record["price_paise"] != expected_price:
                    raise ValueError(
                        f"Price mismatch for product {record['source_id']}"
                    )

            elif (
                record["source_type"] == "faq" and record.get("price_paise") is not None
            ):
                raise ValueError(f"FAQ {record['source_id']} unexpectedly has a price")

        if len(records) != len(products) + len(faqs):
            raise ValueError("Record count does not match source count")

        # 4. Validate the complete Arrow table BEFORE replacing anything.
        arrow_table = pa.Table.from_pylist(
            records,
            schema=KNOWLEDGE_SCHEMA,
        )

        if arrow_table.num_rows != len(records):
            raise ValueError("Unexpected Arrow table row count")

        print(f"Prepared {arrow_table.num_rows} records")
        print("New schema validation successful")

        # 5. Connect to LanceDB.
        db = create_lancedb_connection()

        # 6. Replace the old table with the rebuilt index.
        print("Replacing existing LanceDB table...")

        knowledge_table = db.create_table(
            KNOWLEDGE_TABLE_NAME,
            data=arrow_table,
            mode="overwrite",
        )

        # Create the full-text search index.
        print("Creating full-text search index...")

        knowledge_table.create_fts_index(
            "text",
            replace=True,
        )

        print("Full-text search index created successfully")

        # 7. Verify the newly created table.
        actual_count = knowledge_table.count_rows()

        if actual_count != len(records):
            raise RuntimeError(f"Expected {len(records)} rows, found {actual_count}")

        print("\nKnowledge index rebuild successful!")
        print(f"Table: {KNOWLEDGE_TABLE_NAME}")
        print(f"Products: {len(products)}")
        print(f"FAQs: {len(faqs)}")
        print(f"Total rows: {actual_count}")
        print(f"Schema:\n{knowledge_table.schema}")
        print("\n+++++\n")
        # 8. Print 2 sample products and 2 sample FAQs from LanceDB.
        for source_type in ("product", "faq"):
            rows = (
                knowledge_table.search()
                .where(f"source_type = '{source_type}'")
                .select(["id", "text", "category", "price_paise", "attributes"])
                .limit(2)
                .to_list()
            )

            print(f"\n--- Sample {source_type} records ---")
            for row in rows:
                print(row)

    finally:
        await supabase.remove_all_channels()
        await supabase.postgrest.aclose()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
