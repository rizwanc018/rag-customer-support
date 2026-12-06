class RAGError(Exception):
    """Base exception for expected RAG pipeline failures."""


class LLMServiceError(RAGError):
    """An LLM service request failed."""


class RetrievalError(RAGError):
    """Knowledge retrieval or context preparation failed."""


class InvalidLLMOutputError(RAGError):
    """The LLM returned an invalid or unusable response."""


class RAGTimeoutError(RAGError):
    """The RAG pipeline exceeded its processing deadline."""


class RetryableLLMOutputError(InvalidLLMOutputError):
    """Invalid LLM output eligible for regeneration."""
