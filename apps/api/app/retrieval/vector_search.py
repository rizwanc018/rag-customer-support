from collections.abc import Mapping, Sequence

import numpy as np
from app.exceptions.rag import RetrievalError
from app.ingestion.embedding_service import EMBEDDING_DIMENSION
from lancedb.rerankers import RRFReranker

FILTER_COLUMNS = {
    "source_type": "source_type",
    "category": "category",
    "gender": "attributes.gender",
    "color": "attributes.color",
    "fabric": "attributes.fabric",
    "material": "attributes.material",
}


def build_metadata_filter(
    filters: Mapping[str, str] | None,
    min_price_paise: int | None = None,
    max_price_paise: int | None = None,
) -> str | None:
    if min_price_paise is not None and (
        not isinstance(min_price_paise, int)
        or isinstance(min_price_paise, bool)
        or min_price_paise < 0
    ):
        raise ValueError("min_price_paise must be a non-negative integer")

    if max_price_paise is not None and (
        not isinstance(max_price_paise, int)
        or isinstance(max_price_paise, bool)
        or max_price_paise < 0
    ):
        raise ValueError("max_price_paise must be a non-negative integer")

    if (
        min_price_paise is not None
        and max_price_paise is not None
        and min_price_paise > max_price_paise
    ):
        raise ValueError("Minimum price cannot exceed maximum price")

    conditions = []

    if filters:
        for key, value in filters.items():
            if key not in FILTER_COLUMNS:
                raise ValueError(f"Unsupported metadata filter: {key}")

            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"Invalid value for filter: {key}")

            column = FILTER_COLUMNS[key]
            safe_value = value.replace("'", "''")

            conditions.append(f"{column} = '{safe_value}'")

    # Price constraints apply only to products.
    if min_price_paise is not None or max_price_paise is not None:
        source_type = (filters or {}).get("source_type")

        if source_type is not None and source_type != "product":
            raise ValueError("Price filters can only be applied to products")

        if source_type is None:
            conditions.append("source_type = 'product'")

        if min_price_paise is not None:
            conditions.append(f"price_paise >= {min_price_paise}")

        if max_price_paise is not None:
            conditions.append(f"price_paise <= {max_price_paise}")

    return " AND ".join(conditions) if conditions else None


def search_knowledge(
    table,
    query_vector: Sequence[float],
    top_k: int = 5,
    filters: Mapping[str, str] | None = None,
    min_price_paise: int | None = None,
    max_price_paise: int | None = None,
) -> list[dict]:

    if not isinstance(top_k, int) or isinstance(top_k, bool) or top_k < 1:
        raise ValueError("top_k must be a positive integer")

    vector = np.asarray(query_vector, dtype=np.float32)

    if vector.shape != (EMBEDDING_DIMENSION,):
        raise ValueError(
            f"Expected a {EMBEDDING_DIMENSION}-dimensional query vector, "
            f"got shape {vector.shape}"
        )

    if not np.isfinite(vector).all():
        raise ValueError("Query vector contains non-finite values")

    where_clause = build_metadata_filter(
        filters=filters,
        min_price_paise=min_price_paise,
        max_price_paise=max_price_paise,
    )

    try:
        query = table.search(
            vector,
            vector_column_name="vector",
        ).distance_type("cosine")

        if where_clause:
            query = query.where(
                where_clause,
                prefilter=True,
            )

        return (
            query.limit(top_k)
            .select(
                [
                    "id",
                    "source_id",
                    "source_type",
                    "chunk_index",
                    "text",
                    "category",
                    "price_paise",
                    "attributes",
                    "_distance",
                ]
            )
            .to_list()
        )

    except (OSError, RuntimeError) as exc:
        raise RetrievalError("LanceDB knowledge search failed.") from exc


def hybrid_search_knowledge(
    table,
    query_text: str,
    query_vector: Sequence[float],
    top_k: int = 5,
    filters: Mapping[str, str] | None = None,
    min_price_paise: int | None = None,
    max_price_paise: int | None = None,
) -> list[dict]:

    if not isinstance(query_text, str) or not query_text.strip():
        raise ValueError("Query text cannot be empty")

    if not isinstance(top_k, int) or isinstance(top_k, bool) or top_k < 1:
        raise ValueError("top_k must be a positive integer")

    vector = np.asarray(query_vector, dtype=np.float32)

    if vector.shape != (EMBEDDING_DIMENSION,):
        raise ValueError(
            f"Expected a {EMBEDDING_DIMENSION}-dimensional query vector, "
            f"got shape {vector.shape}"
        )

    if not np.isfinite(vector).all():
        raise ValueError("Query vector contains non-finite values")

    where_clause = build_metadata_filter(
        filters=filters,
        min_price_paise=min_price_paise,
        max_price_paise=max_price_paise,
    )

    try:
        query = (
            table.search(
                query_type="hybrid",
                vector_column_name="vector",
            )
            .vector(vector)
            .text(query_text)
            .distance_type("cosine")
        )

        if where_clause:
            query = query.where(
                where_clause,
                prefilter=True,
            )

        return (
            query.limit(top_k)
            .select(
                [
                    "id",
                    "source_id",
                    "source_type",
                    "chunk_index",
                    "text",
                    "category",
                    "price_paise",
                    "attributes",
                ]
            )
            .rerank(RRFReranker(return_score="all"))
            .to_list()
        )

    except (OSError, RuntimeError) as exc:
        raise RetrievalError("LanceDB hybrid knowledge search failed.") from exc
