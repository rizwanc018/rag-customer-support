from typing import Literal
from uuid import UUID

from app.llm.schemas.query_understanding import QueryIntent
from pydantic import BaseModel, Field


class RAGSource(BaseModel):
    reference: str
    source_id: UUID
    source_type: Literal["product", "faq"]

    distance: float | None = None
    fts_score: float | None = None
    relevance_score: float | None = None
    rerank_score: float | None = None


class RAGProduct(BaseModel):
    """Snapshot of a product the answer relied on, shown as a card in the chat."""

    id: UUID
    name: str
    category: str | None = None
    price_paise: int
    currency: str = "INR"


class RAGResponse(BaseModel):
    intent: QueryIntent

    answer: str = Field(min_length=1)

    sources: list[RAGSource] = Field(
        default_factory=list,
    )

    products: list[RAGProduct] = Field(
        default_factory=list,
    )

    needs_human_handoff: bool = False

    handoff_reason: str | None = None
