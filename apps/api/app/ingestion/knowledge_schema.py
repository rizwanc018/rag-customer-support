import pyarrow as pa

EMBEDDING_DIMENSION = 768

KNOWLEDGE_SCHEMA = pa.schema(
    [
        pa.field("id", pa.string(), nullable=False),
        pa.field("source_id", pa.string(), nullable=False),
        pa.field("source_type", pa.string(), nullable=False),
        pa.field("chunk_index", pa.int32(), nullable=False),
        pa.field("text", pa.string(), nullable=False),
        pa.field("category", pa.string(), nullable=True),
        pa.field(
            "vector",
            pa.list_(pa.float32(), EMBEDDING_DIMENSION),
            nullable=False,
        ),
    ]
)
