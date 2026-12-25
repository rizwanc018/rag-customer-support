import asyncio

from app.api.scripts.semantic_cache_eval_cases import TEST_CASES
from app.ingestion.embedding_service import EmbeddingService
from app.services.semantic_cache_service import SemanticCacheService
from redis.asyncio import Redis


async def evaluate(
    cache: SemanticCacheService,
    version: str,
    threshold: float,
) -> dict:
    tp = fp = tn = fn = 0
    wrong_matches = 0

    for case in TEST_CASES:
        expected_id = case["expected_faq_id"]

        result = await cache.lookup(
            query=case["query"],
            intent="faq",
            version=version,
            distance_threshold=threshold,
        )

        if result is None:
            if expected_id is None:
                tn += 1
            else:
                fn += 1

            continue

        predicted_id = str(result.sources[0].source_id) if result.sources else None

        if expected_id is not None and predicted_id == expected_id:
            tp += 1
        else:
            fp += 1
            print(
                {
                    "query": case["query"],
                    "expected_id": expected_id,
                    "predicted_id": predicted_id,
                    "cached_answer": result.answer,
                }
            )

            if expected_id is not None:
                wrong_matches += 1
                fn += 1

    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0

    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0

    return {
        "threshold": threshold,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "wrong_matches": wrong_matches,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
    }


async def main() -> None:
    redis = Redis.from_url(
        "redis://localhost:6380/0",
        decode_responses=False,
    )

    try:
        cache = SemanticCacheService(
            redis=redis,
            embedding_service=EmbeddingService(),
        )

        version = await cache.get_version()

        # thresholds = [0.05, 0.1, 0.15, 0.2, 0.25, 0.3]
        thresholds = [0.06, 0.07, 0.08, 0.09, 0.10]

        for threshold in thresholds:
            metrics = await evaluate(cache, version, threshold)
            print(metrics)

    finally:
        await redis.aclose()


if __name__ == "__main__":
    asyncio.run(main())
