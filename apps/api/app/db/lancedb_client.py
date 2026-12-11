from datetime import timedelta
from pathlib import Path

import lancedb

from app.ingestion.knowledge_schema import KNOWLEDGE_SCHEMA, KNOWLEDGE_TABLE_NAME

LANCEDB_URI = str(Path(__file__).resolve().parents[2] / "data" / "lancedb")


def create_lancedb_connection():
    return lancedb.connect(
        LANCEDB_URI, read_consistency_interval=timedelta(seconds=120)
    )


def get_knowledge_table(db):
    if KNOWLEDGE_TABLE_NAME in db.table_names():
        return db.open_table(KNOWLEDGE_TABLE_NAME)

    return db.create_table(
        KNOWLEDGE_TABLE_NAME,
        schema=KNOWLEDGE_SCHEMA,
        mode="create",
    )


def open_knowledge_table(db):
    if not db.table_exists([KNOWLEDGE_TABLE_NAME]):
        raise RuntimeError(
            f"LanceDB table {KNOWLEDGE_TABLE_NAME} does not exist. "
            "Run the knowledge indexing process before starting the API."
        )

    return db.open_table(KNOWLEDGE_TABLE_NAME)
