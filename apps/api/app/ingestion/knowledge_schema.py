import pyarrow as pa

from app.ingestion.embedding_service import EMBEDDING_DIMENSION

KNOWLEDGE_TABLE_NAME = "knowledge_base"


ATTRIBUTES_SCHEMA = pa.struct(
    [
        pa.field("gender", pa.string()),
        pa.field("color", pa.string()),
        pa.field("fabric", pa.string()),
        pa.field("material", pa.string()),
        pa.field("sizes", pa.list_(pa.string())),
    ]
)


KNOWLEDGE_SCHEMA = pa.schema(
    [
        pa.field("id", pa.string(), nullable=False),
        pa.field("source_id", pa.string(), nullable=False),
        pa.field("source_type", pa.string(), nullable=False),
        pa.field("chunk_index", pa.int32(), nullable=False),
        pa.field("text", pa.string(), nullable=False),
        pa.field("category", pa.string(), nullable=True),
        pa.field("price_paise", pa.int64(), nullable=True),
        pa.field("attributes", ATTRIBUTES_SCHEMA, nullable=True),
        pa.field(
            "vector",
            pa.list_(pa.float32(), EMBEDDING_DIMENSION),
            nullable=False,
        ),
    ]
)
