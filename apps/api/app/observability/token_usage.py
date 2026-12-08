import mlflow
from mlflow.tracing.constant import SpanAttributeKey
from openai.types.responses import Response

# USD per 1 million tokens
MODEL_PRICING = {
    "gpt-6-luna": {
        "input": 0.10,
        "cached_input": 0.01,
        "output": 0.50,
    },
}


def record_token_usage(response: Response) -> None:
    span = mlflow.get_current_active_span()

    if span is None:
        return

    span.set_attribute("llm.model", response.model)

    usage = response.usage

    if usage is None:
        return

    input_tokens = usage.input_tokens
    output_tokens = usage.output_tokens
    cached_tokens = usage.input_tokens_details.cached_tokens

    span.set_attributes(
        {
            "llm.cached_tokens": cached_tokens,
            "llm.reasoning_tokens": (usage.output_tokens_details.reasoning_tokens),
        }
    )

    # MLflow reads this key to show token counts in the trace list
    span.set_attribute(
        SpanAttributeKey.CHAT_USAGE,
        {
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": usage.total_tokens,
        },
    )

    pricing = MODEL_PRICING.get(response.model)

    if pricing is None:
        return

    uncached_tokens = input_tokens - cached_tokens

    cost_usd = (
        uncached_tokens * pricing["input"]
        + cached_tokens * pricing["cached_input"]
        + output_tokens * pricing["output"]
    ) / 1_000_000

    span.set_attribute(
        "llm.estimated_cost_usd",
        cost_usd,
    )
