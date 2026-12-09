from typing import Literal

from pydantic import BaseModel, Field

FactStatus = Literal[
    "correct",
    "missing",
    "contradicted",
]


class FactEvaluation(BaseModel):
    fact_index: int = Field(
        ge=0,
        description="Zero-based index of the expected fact.",
    )

    status: FactStatus = Field(
        description="Classification of the expected fact.",
    )

    reason: str = Field(
        min_length=1,
        description="Brief explanation of the classification.",
    )


class CorrectnessEvaluation(BaseModel):
    facts: list[FactEvaluation] = Field(
        min_length=1,
        description=(
            "Evaluation of every expected fact, with exactly one result per fact."
        ),
    )


ClaimStatus = Literal[
    "supported",
    "unsupported",
    "contradicted",
]


class ClaimEvaluation(BaseModel):
    claim: str = Field(
        min_length=1,
        description=(
            "An individual factual claim extracted from the generated answer."
        ),
    )

    status: ClaimStatus = Field(
        description="Whether the retrieved context supports the claim.",
    )

    reason: str = Field(
        min_length=1,
        description="Brief explanation of the classification.",
    )


class FaithfulnessEvaluation(BaseModel):
    claims: list[ClaimEvaluation] = Field(
        description=(
            "All distinct factual claims extracted from "
            "the generated answer and their evaluations. "
            "An empty list is allowed when there are no factual claims."
        ),
    )
