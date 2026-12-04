import pyarrow as pa

from app.ingestion.knowledge_schema import KNOWLEDGE_SCHEMA
from app.ingestion.text_builder import (
    build_faq_text,
    build_product_text,
)


def build_knowledge_records(
    products: list[dict], faqs: list[dict], embedding_service
) -> list[dict]:

    records = []

    for product in products:
        records.append(
            {
                "id": f"product:{product['id']}",
                "source_id": str(product["id"]),
                "source_type": "product",
                "chunk_index": 0,
                "text": build_product_text(product),
                "category": product.get("category"),
                "price_paise": product.get("price_paise"),
                "attributes": build_product_attributes(product),
            }
        )

    for faq in faqs:
        records.append(
            {
                "id": f"faq:{faq['id']}",
                "source_id": str(faq["id"]),
                "source_type": "faq",
                "chunk_index": 0,
                "text": build_faq_text(faq),
                "category": faq.get("category"),
            }
        )

    if not records:
        return []

    texts = [record["text"] for record in records]

    embeddings = embedding_service.embed_documents(texts)

    if len(embeddings) != len(records):
        raise ValueError("Embedding count does not match record count")

    for record, embedding in zip(records, embeddings):
        record["vector"] = embedding

    return records


def build_product_attributes(product: dict) -> dict:
    raw_attributes = product.get("attributes") or {}

    if not isinstance(raw_attributes, dict):
        raw_attributes = {}

    raw_sizes = raw_attributes.get("sizes")

    if not isinstance(raw_sizes, list):
        raw_sizes = []

    return {
        "gender": raw_attributes.get("gender"),
        "color": raw_attributes.get("color"),
        "fabric": raw_attributes.get("fabric"),
        "material": raw_attributes.get("material"),
        "sizes": [str(size) for size in raw_sizes if size is not None],
    }


def upsert_knowledge_records(table, records: list[dict]) -> None:
    if not records:
        return

    arrow_table = pa.Table.from_pylist(
        records,
        schema=KNOWLEDGE_SCHEMA,
    )

    (
        table.merge_insert("id")
        .when_matched_update_all()
        .when_not_matched_insert_all()
        .execute(arrow_table)
    )


def delete_knowledge_record(table, record_id: str) -> None:
    table.delete(f"id = '{record_id}'")
