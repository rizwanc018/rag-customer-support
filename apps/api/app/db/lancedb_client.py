from pathlib import Path

import lancedb

from app.ingestion.knowledge_schema import KNOWLEDGE_SCHEMA

LANCEDB_URI = str(Path(__file__).resolve().parents[2] / "data" / "lancedb")


def create_lancedb_connection():
    return lancedb.connect(LANCEDB_URI)


def get_knowledge_table(db):
    if "knowledge_base" in db.table_names():
        return db.open_table("knowledge_base")

    return db.create_table(
        "knowledge_base",
        schema=KNOWLEDGE_SCHEMA,
        mode="create",
    )
