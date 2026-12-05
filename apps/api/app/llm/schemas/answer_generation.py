from typing import Self

from pydantic import BaseModel, Field, model_validator


class AnswerGeneration(BaseModel):
    answer: str = Field(
        min_length=1,
        description="The customer-facing response.",
    )

    source_references: list[str] = Field(
        description=(
            "References to retrieved sources used to generate "
            "the answer, such as S1 or S2."
        ),
    )

    needs_human_handoff: bool = Field(
        description=(
            "Whether the customer's request requires "
            "assistance from a human support agent."
        ),
    )

    handoff_reason: str | None = Field(
        description=(
            "Internal reason for recommending human handoff. "
            "Null when human handoff is not needed."
        ),
    )

    @model_validator(mode="after")
    def validate_response(self) -> Self:
        if not self.answer.strip():
            raise ValueError("Answer cannot be empty.")

        if self.needs_human_handoff:
            if not self.handoff_reason or not self.handoff_reason.strip():
                raise ValueError(
                    "Handoff reason is required when human handoff is needed."
                )

        elif self.handoff_reason is not None:
            raise ValueError(
                "Handoff reason must be null when human handoff is not needed."
            )

        return self
