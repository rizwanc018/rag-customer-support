from app.exceptions.rag import (
    InvalidLLMOutputError,
    LLMServiceError,
    RAGError,
    RAGTimeoutError,
    RetrievalError,
)


def get_rag_fallback_message(error: RAGError) -> str:
    if isinstance(error, RAGTimeoutError):
        return (
            "I'm taking longer than expected to respond. Please try again in a moment."
        )

    if isinstance(error, RetrievalError):
        return (
            "I'm having trouble accessing our store information "
            "right now. Please try again in a moment."
        )

    if isinstance(error, LLMServiceError):
        return "I'm having trouble responding right now. Please try again in a moment."

    if isinstance(error, InvalidLLMOutputError):
        return (
            "I couldn't prepare a reliable response to your question. Please try again."
        )

    return "Something went wrong. Please try again in a moment."
