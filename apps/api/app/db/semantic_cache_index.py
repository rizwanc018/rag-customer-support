from redis.asyncio import Redis
from redis.commands.search.field import TagField, VectorField
from redis.commands.search.index_definition import (
    IndexDefinition,
    IndexType,
)
from redis.exceptions import ResponseError

from app.ingestion.embedding_service import EMBEDDING_DIMENSION

INDEX_NAME = "idx:semantic_cache"
KEY_PREFIX = "semantic_cache:"

INDEX_NOT_FOUND_MESSAGES = (
    "index not found",  # newer Redis
    "unknown index name",  # older versions
    "no such index",
)


async def ensure_semantic_cache_index(redis: Redis) -> None:
    try:
        await redis.ft(INDEX_NAME).info()
        return
    except ResponseError as exc:
        message = str(exc).lower()
        if not any(text in message for text in INDEX_NOT_FOUND_MESSAGES):
            raise

    schema = (
        TagField("intent"),
        TagField("version"),
        VectorField(
            "embedding",
            "FLAT",
            {
                "TYPE": "FLOAT32",
                "DIM": EMBEDDING_DIMENSION,
                "DISTANCE_METRIC": "COSINE",
            },
        ),
    )

    try:
        await redis.ft(INDEX_NAME).create_index(
            fields=schema,  # type: ignore
            definition=IndexDefinition(
                prefix=[KEY_PREFIX],
                index_type=IndexType.HASH,
            ),
        )
    except ResponseError as exc:
        if "index already exists" not in str(exc).lower():
            raise
