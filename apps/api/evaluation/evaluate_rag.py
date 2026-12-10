import argparse
import asyncio
import json
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from statistics import mean
from time import perf_counter
from typing import Any, Literal, cast

import mlflow
from app.config import settings
from app.db.lancedb_client import create_lancedb_connection, open_knowledge_table
from app.db.supabase import create_supabase_client
from app.ingestion.embedding_service import EmbeddingService
from app.llm.openai_client import create_openai_client
from app.llm.schemas.conversation_history import ConversationMessage
from app.observability.mflow_config import configure_mlflow
from app.retrieval.reranking_service import RerankingService
from app.retrieval.retrieval_service import RetrievalService
from app.services.answer_generation_service import AnswerGenerationService
from app.services.query_understanding_service import QueryUnderstandingService
from app.services.rag_service import RAGService
from evaluation.answer_evaluator import (
    AnswerEvaluator,
    calculate_correctness_score,
    calculate_faithfulness_score,
)

from supabase import AsyncClient

DATASET_PATH = Path(__file__).parent / "dataset.json"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Evaluate the RAG customer support pipeline."
    )

    parser.add_argument(
        "--search-mode",
        choices=["vector", "hybrid"],
        default="hybrid",
        help="Retrieval method used during evaluation.",
    )

    parser.add_argument(
        "--rerank",
        action="store_true",
        help="Enable cross-encoder reranking.",
    )

    parser.add_argument(
        "--rerank-threshold",
        type=float,
        default=None,
        help="Minimum reranking score required to retain a document.",
    )

    return parser.parse_args()


def load_dataset() -> list[dict[str, Any]]:
    with DATASET_PATH.open("r", encoding="utf-8") as file:
        return json.load(file)


def evaluate_intent(
    expected: str,
    actual: str,
) -> bool:
    return expected == actual


def evaluate_filters(
    expected: dict[str, Any],
    actual: dict[str, Any],
) -> bool:
    actual_filters = {key: value for key, value in actual.items() if value is not None}

    return expected == actual_filters


def evaluate_price(
    expected: float | str | None,
    actual: float | str | None,
) -> bool:
    if expected is None or actual is None:
        return expected is None and actual is None

    return Decimal(str(expected)) == Decimal(str(actual))


def evaluate_retrieval(
    expected_ids: list[str],
    retrieved_ids: list[str],
) -> dict[str, float | bool | None]:

    expected = set(expected_ids)
    retrieved = set(retrieved_ids)

    relevant_count = len(expected & retrieved)

    if not expected:
        return {
            "precision": None,
            "recall": None,
            "reciprocal_rank": None,
            "empty_retrieval_correct": not retrieved,
        }

    precision = relevant_count / len(retrieved) if retrieved else 0.0

    recall = relevant_count / len(expected)

    reciprocal_rank = 0.0

    for rank, source_id in enumerate(retrieved_ids, start=1):
        if source_id in expected:
            reciprocal_rank = 1.0 / rank
            break

    return {
        "precision": precision,
        "recall": recall,
        "reciprocal_rank": reciprocal_rank,
        "empty_retrieval_correct": None,
    }


def evaluate_handoff(
    expected: bool,
    actual: bool,
) -> bool:
    return expected == actual


async def load_source_mappings(
    supabase: AsyncClient,
) -> tuple[dict[str, str], dict[str, str]]:

    products_response = await (
        supabase.table("products").select("id, name").eq("is_active", True).execute()
    )

    faqs_response = await (
        supabase.table("faqs").select("id, question").eq("is_active", True).execute()
    )

    products = cast(list[dict[str, Any]], products_response.data)
    faqs = cast(list[dict[str, Any]], faqs_response.data)

    product_mapping = {product["name"]: str(product["id"]) for product in products}

    faq_mapping = {faq["question"]: str(faq["id"]) for faq in faqs}

    return product_mapping, faq_mapping


def resolve_expected_source_ids(
    case: dict[str, Any],
    product_mapping: dict[str, str],
    faq_mapping: dict[str, str],
) -> list[str] | None:

    if "expected_products" not in case and "expected_faqs" not in case:
        return None

    expected_ids = []

    for name in case.get("expected_products", []):
        if name not in product_mapping:
            raise ValueError(f"Unknown product in case {case['id']}: {name}")

        expected_ids.append(product_mapping[name])

    for question in case.get("expected_faqs", []):
        if question not in faq_mapping:
            raise ValueError(f"Unknown FAQ in case {case['id']}: {question}")

        expected_ids.append(faq_mapping[question])

    return expected_ids


def extract_trace_results(
    trace_id: str,
) -> dict[str, Any]:

    mlflow.flush_trace_async_logging()

    trace = mlflow.get_trace(trace_id)

    if trace is None:
        raise RuntimeError(f"MLflow trace not found: {trace_id}")

    spans = {span.name: span for span in trace.data.spans}

    understanding_span = spans.get("query_understanding")

    if understanding_span is None:
        raise RuntimeError("Query understanding span is missing.")

    retrieval_span = spans.get("retrieval")
    context_span = spans.get("context_construction")

    return {
        "query_understanding": understanding_span.outputs,
        "retrieval_results": (
            retrieval_span.outputs if retrieval_span is not None else None
        ),
        "context": (context_span.outputs if context_span is not None else None),
    }


def extract_retrieved_source_ids(
    retrieval_results: list[dict[str, Any]],
) -> list[str]:

    return [str(result["source_id"]) for result in retrieval_results]


async def evaluate_case(
    case: dict[str, Any],
    rag_service: RAGService,
    answer_evaluator: AnswerEvaluator,
    product_mapping: dict[str, str],
    faq_mapping: dict[str, str],
    top_k: int = 5,
) -> dict[str, Any]:

    expected_ids = resolve_expected_source_ids(
        case,
        product_mapping,
        faq_mapping,
    )

    history = [
        ConversationMessage.model_validate(message)
        for message in case.get("conversation_history", [])
    ]

    previous_trace_id = mlflow.get_last_active_trace_id()

    started_at = perf_counter()

    response = await rag_service.process_message(
        customer_message=case["question"],
        top_k=top_k,
        conversation_history=history,
    )

    latency_ms = (perf_counter() - started_at) * 1000

    trace_id = mlflow.get_last_active_trace_id()

    if not trace_id or trace_id == previous_trace_id:
        raise RuntimeError("No new MLflow trace was generated.")

    trace_results = extract_trace_results(trace_id)

    understanding = trace_results["query_understanding"]
    retrieval_results = trace_results["retrieval_results"]

    metrics: dict[str, bool | float | None] = {
        "intent_correct": evaluate_intent(
            case["expected_intent"],
            understanding["intent"],
        ),
        "handoff_correct": evaluate_handoff(
            case["expected_human_handoff"],
            response.needs_human_handoff,
        ),
    }

    if "expected_filters" in case:
        metrics["filters_correct"] = evaluate_filters(
            case["expected_filters"],
            understanding.get("metadata_filters") or {},
        )

    for field in ("min_price_rupees", "max_price_rupees"):
        expected_field = f"expected_{field}"

        if expected_field in case:
            metrics[f"{field}_correct"] = evaluate_price(
                case[expected_field],
                understanding.get(field),
            )

    retrieved_ids = (
        extract_retrieved_source_ids(retrieval_results)
        if retrieval_results is not None
        else []
    )

    if expected_ids is not None:
        metrics["retrieval_executed"] = retrieval_results is not None

        retrieval_metrics = evaluate_retrieval(
            expected_ids=expected_ids,
            retrieved_ids=retrieved_ids,
        )

        if retrieval_results is None and not expected_ids:
            retrieval_metrics["empty_retrieval_correct"] = False

        metrics.update(retrieval_metrics)  # type: ignore

    correctness_evaluation = None
    correctness_error = None

    expected_facts = case.get("expected_facts", [])

    if expected_facts:
        try:
            correctness_evaluation = await answer_evaluator.evaluate_correctness(
                question=case["question"],
                answer=response.answer,
                expected_facts=expected_facts,
            )

            metrics["answer_correctness"] = calculate_correctness_score(
                correctness_evaluation
            )

        except Exception as exc:  # noqa: BLE001
            correctness_error = str(exc)
            metrics["answer_correctness"] = None

    faithfulness_evaluation = None
    faithfulness_error = None

    context = trace_results["context"]

    if context and context["context_text"].strip():
        try:
            faithfulness_evaluation = await answer_evaluator.evaluate_faithfulness(
                question=case["question"],
                answer=response.answer,
                context_text=context["context_text"],
            )

            metrics["answer_faithfulness"] = calculate_faithfulness_score(
                faithfulness_evaluation
            )

        except Exception as exc:  # noqa: BLE001
            faithfulness_error = str(exc)
            metrics["answer_faithfulness"] = None

    return {
        "case_id": case["id"],
        "category": case["category"],
        "question": case["question"],
        "trace_id": trace_id,
        "latency_ms": round(latency_ms, 2),
        "expected": case,
        "actual": {
            "query_understanding": understanding,
            "retrieval_executed": retrieval_results is not None,
            "retrieved_source_ids": retrieved_ids,
            "expected_source_ids": expected_ids,
            "context": trace_results["context"],
            "response": response.model_dump(mode="json"),
        },
        "correctness_evaluation": (
            correctness_evaluation.model_dump(mode="json")
            if correctness_evaluation is not None
            else None
        ),
        "correctness_error": correctness_error,
        "faithfulness_evaluation": (
            faithfulness_evaluation.model_dump(mode="json")
            if faithfulness_evaluation is not None
            else None
        ),
        "faithfulness_error": faithfulness_error,
        "metrics": metrics,
    }


def aggregate_metrics(
    results: list[dict[str, Any]],
) -> dict[str, Any]:

    metric_values: dict[str, list[float]] = {}
    latencies = []

    successful_cases = 0
    failed_cases = 0

    for result in results:
        if "error" in result:
            failed_cases += 1
            continue

        successful_cases += 1
        latencies.append(result["latency_ms"])

        for name, value in result["metrics"].items():
            if value is None:
                continue

            metric_values.setdefault(name, []).append(float(value))

    return {
        "total_cases": len(results),
        "successful_cases": successful_cases,
        "execution_failures": failed_cases,
        "execution_success_rate": (
            successful_cases / len(results) if results else None
        ),
        "average_latency_ms": (round(mean(latencies), 2) if latencies else None),
        "correctness_evaluation_failures": sum(
            result.get("correctness_error") is not None for result in results
        ),
        "faithfulness_evaluation_failures": sum(
            result.get("faithfulness_error") is not None for result in results
        ),
        "metrics": {
            name: {
                "score": round(mean(values), 4),
                "evaluated_cases": len(values),
            }
            for name, values in metric_values.items()
        },
    }


RESULTS_DIR = Path(__file__).parent / "results"


def save_results(
    results: list[dict[str, Any]],
    summary: dict[str, Any],
    search_mode: str,
    top_k: int,
    rerank_enabled: bool,
    rerank_score_threshold: float | None,
) -> Path:

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S_%f")
    mode_name = f"{search_mode}_reranked" if rerank_enabled else search_mode
    if rerank_score_threshold is not None:
        mode_name += "_filtered"
    output_path = RESULTS_DIR / f"evaluation_{mode_name}_{timestamp}.json"

    report = {
        "created_at": datetime.now(UTC).isoformat(),
        "model": settings.OPENAI_CHAT_MODEL,
        "search_mode": search_mode,
        "top_k": top_k,
        "rerank_enabled": rerank_enabled,
        "rerank_score_threshold": rerank_score_threshold,
        "summary": summary,
        "results": results,
    }

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(
            report,
            file,
            ensure_ascii=False,
            indent=2,
        )

    return output_path


def log_evaluation_to_mlflow(
    summary: dict[str, Any],
    output_path: Path,
    top_k: int,
    search_mode: Literal["vector", "hybrid"],
    rerank_enabled: bool,
    rerank_score_threshold: float | None,
) -> None:

    mode_name = f"{search_mode}_reranked" if rerank_enabled else search_mode
    if rerank_score_threshold is not None:
        mode_name += "_filtered"

    with mlflow.start_run(run_name=f"rag-evaluation-{mode_name}"):
        mlflow.log_params(
            {
                "model": settings.OPENAI_CHAT_MODEL,
                "top_k": top_k,
                "dataset": DATASET_PATH.name,
                "judge_model": settings.OPENAI_CHAT_MODEL,
                "search_mode": search_mode,
                "rerank_enabled": rerank_enabled,
                "rerank_score_threshold": rerank_score_threshold,
            }
        )

        mlflow.log_metrics(
            {
                "total_cases": summary["total_cases"],
                "successful_cases": summary["successful_cases"],
                "execution_failures": summary["execution_failures"],
                "correctness_evaluation_failures": (
                    summary["correctness_evaluation_failures"]
                ),
                "faithfulness_evaluation_failures": (
                    summary["faithfulness_evaluation_failures"]
                ),
            }
        )

        for name in (
            "average_latency_ms",
            "execution_success_rate",
        ):
            if summary[name] is not None:
                mlflow.log_metric(name, summary[name])

        for name, result in summary["metrics"].items():
            mlflow.log_metric(
                name,
                result["score"],
            )

            mlflow.log_metric(
                f"{name}_evaluated_cases",
                result["evaluated_cases"],
            )

        mlflow.log_artifact(str(output_path))


async def main() -> None:
    args = parse_args()

    search_mode = cast(
        Literal["vector", "hybrid"],
        args.search_mode,
    )

    rerank_enabled = args.rerank
    rerank_score_threshold = args.rerank_threshold

    if rerank_score_threshold is not None and not rerank_enabled:
        raise ValueError("--rerank-threshold requires --rerank.")

    if not settings.MLFLOW_ENABLED:
        raise RuntimeError("MLflow must be enabled for evaluation.")

    configure_mlflow()

    dataset = load_dataset()
    top_k = 5

    supabase = None
    openai_client = None
    lancedb = None

    results = []

    try:
        supabase = await create_supabase_client()

        product_mapping, faq_mapping = await load_source_mappings(supabase)

        # Validate expected sources before making LLM calls.
        for case in dataset:
            resolve_expected_source_ids(
                case,
                product_mapping,
                faq_mapping,
            )

        openai_client = create_openai_client()
        embedding_service = EmbeddingService()
        lancedb = create_lancedb_connection()
        knowledge_table = open_knowledge_table(lancedb)
        reranking_service = RerankingService() if rerank_enabled else None

        retrieval_service = RetrievalService(
            embedding_service=embedding_service,
            knowledge_table=knowledge_table,
            search_mode=search_mode,
            reranking_service=reranking_service,
            rerank_score_threshold=rerank_score_threshold,
        )

        query_understanding_service = QueryUnderstandingService(
            openai_client=openai_client,
        )

        answer_generation_service = AnswerGenerationService(
            openai_client=openai_client,
        )

        answer_evaluator = AnswerEvaluator(
            openai_client=openai_client,
        )

        rag_service = RAGService(
            retrieval_service=retrieval_service,
            supabase=supabase,
            query_understanding_service=query_understanding_service,
            answer_generation_service=answer_generation_service,
        )

        print(f"Running {len(dataset)} evaluation cases")
        print(f"Model: {settings.OPENAI_CHAT_MODEL}")
        print(f"Top K: {top_k}")
        print(f"Search mode: {search_mode}")
        print(f"Reranking enabled: {rerank_enabled}")
        print(f"Rerank score threshold: {rerank_score_threshold}")

        for index, case in enumerate(dataset, start=1):
            print(f"\n[{index}/{len(dataset)}] {case['id']}")

            print(case["question"])

            try:
                result = await evaluate_case(
                    case=case,
                    rag_service=rag_service,
                    answer_evaluator=answer_evaluator,
                    product_mapping=product_mapping,
                    faq_mapping=faq_mapping,
                    top_k=top_k,
                )

                results.append(result)

                print(
                    json.dumps(
                        result["metrics"],
                        indent=2,
                    )
                )

            except Exception as exc:
                results.append(
                    {
                        "case_id": case["id"],
                        "category": case["category"],
                        "question": case["question"],
                        "error": str(exc),
                        "error_type": type(exc).__name__,
                    }
                )

                print(f"Execution failed: {exc}")

        summary = aggregate_metrics(results)

        output_path = save_results(
            results=results,
            summary=summary,
            search_mode=search_mode,
            top_k=top_k,
            rerank_enabled=rerank_enabled,
            rerank_score_threshold=rerank_score_threshold,
        )

        print("\nEvaluation summary")

        print(
            json.dumps(
                summary,
                indent=2,
            )
        )

        print(f"\nResults saved to: {output_path}")

        log_evaluation_to_mlflow(
            summary=summary,
            output_path=output_path,
            top_k=top_k,
            search_mode=search_mode,
            rerank_enabled=rerank_enabled,
            rerank_score_threshold=rerank_score_threshold,
        )

    finally:
        if supabase is not None:
            await supabase.remove_all_channels()
            await supabase.postgrest.aclose()

        if openai_client is not None:
            await openai_client.close()

        if lancedb is not None:
            lancedb.close()


if __name__ == "__main__":
    asyncio.run(main())
