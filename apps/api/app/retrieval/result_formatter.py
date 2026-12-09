from typing import Any


def format_retrieval_results(
    results: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    formatted_results = []

    for result in results:
        formatted_results.append(
            {
                "id": result["id"],
                "source_id": result["source_id"],
                "source_type": result["source_type"],
                "text": result["text"],
                "category": result.get("category"),
                "price_paise": result.get("price_paise"),
                "attributes": result.get("attributes"),
                "distance": result.get("_distance"),
                "fts_score": result.get("_score"),
                "relevance_score": result.get("_relevance_score"),
            }
        )

    return formatted_results
