from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

QueryIntent = Literal[
    "product_search",
    "faq",
    "human_handoff",
    "clarification",
    "out_of_scope",
]


class MetadataFilters(BaseModel):
    category: str | None = None
    gender: str | None = None
    color: str | None = None
    fabric: str | None = None
    material: str | None = None


class QueryUnderstanding(BaseModel):
    intent: QueryIntent = Field(description="The customer's primary intent.")
    search_query: str | None = Field(
        default=None,
        description=(
            "A concise search query for product or FAQ retrieval. "
            "Null when retrieval is not needed."
        ),
    )
    metadata_filters: MetadataFilters = Field(
        description=(
            "Supported product metadata filters. "
            "Leave fields null when the customer did not specify them."
        ),
    )
    min_price_rupees: Decimal | None = Field(
        default=None,
        ge=0,
        decimal_places=2,
        description="Minimum requested product price in INR rupees.",
    )

    max_price_rupees: Decimal | None = Field(
        default=None,
        ge=0,
        decimal_places=2,
        description="Maximum requested product price in INR rupees.",
    )

    clarification_question: str | None = Field(
        default=None,
        description=(
            "A short question to ask the customer when clarification "
            "is needed. Null otherwise."
        ),
    )
