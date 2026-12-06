import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.exceptions.rag import (
    InvalidLLMOutputError,
    LLMServiceError,
    RAGError,
    RAGTimeoutError,
    RetrievalError,
    RetryableLLMOutputError,
)
from app.services.rag_fallback_services import get_rag_fallback_message


def test_rag_fallback():
    errors = [
        LLMServiceError("Simulated LLM failure"),
        RetrievalError("Simulated retrieval failure"),
        InvalidLLMOutputError("Simulated invalid output"),
        RetryableLLMOutputError("Simulated invalid references"),
        RAGTimeoutError("Simulated timeout"),
        RAGError("Simulated unknown RAG failure"),
    ]

    for error in errors:
        message = get_rag_fallback_message(error)

        assert message.strip()
        assert str(error) not in message

        print(f"{type(error).__name__}:")
        print(message)
        print()

    print("PASS: All fallback messages generated")


if __name__ == "__main__":
    test_rag_fallback()
