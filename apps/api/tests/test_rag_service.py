"""Manual end-to-end check of RAGService against the real LanceDB and Supabase.

Run from apps/api:
    uv run python tests/test_rag_service.py
    uv run python tests/test_rag_service.py "return policy" --top-k 3
    uv run python tests/test_rag_service.py "running shoes" --filter gender=Men --prices
"""

import argparse
import asyncio
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.lancedb_client import create_lancedb_connection, open_knowledge_table
from app.db.supabase import create_supabase_client
from app.ingestion.embedding_service import EmbeddingService
from app.retrieval.retrieval_service import RetrievalService
from app.services.rag_service import RAGService

# (query, filters, include_prices), used when no query is given.
DEFAULT_CASES: list[tuple[str, dict[str, str] | None, bool]] = [
    ("comfortable running shoes", {"gender": "Men"}, True),
    ("comfortable running shoes", {"gender": "Men"}, False),
    ("what is your return policy?", None, False),
    ("cotton clothing", {"source_type": "product"}, True),
]


def parse_filter(value: str) -> tuple[str, str]:
    key, separator, filter_value = value.partition("=")

    if not separator:
        raise argparse.ArgumentTypeError(f"Expected key=value, got {value!r}")

    return key, filter_value


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Try RAGService.retrieve_context")
    parser.add_argument("query", nargs="?", help="omit to run the default cases")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument(
        "--filter",
        type=parse_filter,
        action="append",
        default=[],
        help="key=value, repeatable",
    )
    parser.add_argument("--prices", action="store_true")
    return parser.parse_args()


def print_context(context: dict[str, Any]) -> None:
    if not context["sources"]:
        print("(no results)")
        return

    print(context["context_text"])
    print("\nSources:")

    for source in context["sources"]:
        print(
            f"  {source['reference']}  {source['source_type']:<8}"
            f"{source['source_id']}  distance={source['distance']:.4f}"
        )


async def main() -> None:
    args = parse_args()
    cases = (
        [(args.query, dict(args.filter) or None, args.prices)]
        if args.query
        else DEFAULT_CASES
    )

    db = create_lancedb_connection()
    retrieval_service = RetrievalService(
        embedding_service=EmbeddingService(),
        knowledge_table=open_knowledge_table(db),
    )
    supabase = await create_supabase_client()

    try:
        rag_service = RAGService(retrieval_service, supabase)

        for query, filters, include_prices in cases:
            print(
                f"\n=== {query!r}  top_k={args.top_k}  filters={filters}  "
                f"include_prices={include_prices} ==="
            )
            context = await rag_service.retrieve_context(
                query,
                top_k=args.top_k,
                filters=filters,
                include_prices=include_prices,
            )
            print_context(context)
    finally:
        await supabase.postgrest.aclose()
        db.close()


if __name__ == "__main__":
    asyncio.run(main())
