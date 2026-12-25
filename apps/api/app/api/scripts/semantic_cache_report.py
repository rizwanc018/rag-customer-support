from collections import Counter, defaultdict
from statistics import mean
from typing import cast

import mlflow
from app.config import settings
from mlflow.entities import Trace


def main() -> None:
    mlflow.set_tracking_uri(settings.MLFLOW_TRACKING_URI)

    experiment = mlflow.get_experiment_by_name(settings.MLFLOW_EXPERIMENT_NAME)

    if experiment is None:
        print("MLflow experiment not found")
        return

    # search_traces is typed as DataFrame | list[Trace]; return_type="list" gives the latter
    traces = cast(
        list[Trace],
        mlflow.search_traces(
            experiment_ids=[experiment.experiment_id],
            filter_string="trace.status = 'OK'",
            max_results=1000,
            return_type="list",
        ),
    )

    counts = Counter()
    latencies = defaultdict(list)

    for trace in traces:
        spans = {span.name: span for span in trace.data.spans}

        root = spans.get("RAGService.process_message")
        lookup = spans.get("semantic_cache_lookup")

        if root is None or lookup is None:
            continue

        status = lookup.get_attribute("cache_status")

        if status not in {"hit", "miss", "bypass", "error"}:
            continue

        counts[status] += 1

        if root.end_time_ns is not None:
            duration_ms = (root.end_time_ns - root.start_time_ns) / 1_000_000

            latencies[status].append(duration_ms)

    hits = counts["hit"]
    misses = counts["miss"]

    hit_rate = hits / (hits + misses) if hits + misses else 0.0

    print("Cache statistics:", dict(counts))
    print(f"Cache hit rate: {hit_rate:.2%}")
    print(f"Answer generations avoided: {hits}")

    if latencies["hit"] and latencies["miss"]:
        hit_ms = mean(latencies["hit"])
        miss_ms = mean(latencies["miss"])

        print(f"Average hit latency: {hit_ms:.2f} ms")
        print(f"Average miss latency: {miss_ms:.2f} ms")

        if miss_ms > 0:
            reduction = (miss_ms - hit_ms) / miss_ms
            print(f"Latency reduction: {reduction:.2%}")


if __name__ == "__main__":
    main()
