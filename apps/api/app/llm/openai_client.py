from app.config import settings
from openai import AsyncOpenAI


def create_openai_client() -> AsyncOpenAI:
    api_key = settings.OPENAI_API_KEY

    if api_key is None or not api_key.get_secret_value().strip():
        raise RuntimeError(
            "OPENAI_API_KEY is not configured. "
            "Add it to your environment before using AI features."
        )

    return AsyncOpenAI(
        api_key=api_key.get_secret_value(),
        timeout=settings.OPENAI_TIMEOUT_SECONDS,
        max_retries=settings.OPENAI_MAX_RETRIES,
    )
