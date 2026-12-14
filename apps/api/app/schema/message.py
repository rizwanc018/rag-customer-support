from datetime import datetime
from typing import Any
from uuid import UUID

from app.db.models.conversation import ConversationStatus
from pydantic import BaseModel, ConfigDict, Field, model_validator


class CreateMessageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    content: str = Field(
        min_length=1,
        max_length=5000,
    )


class MessageProduct(BaseModel):
    id: UUID
    name: str
    category: str | None = None
    price_paise: int
    currency: str = "INR"


class MessageResponse(BaseModel):
    id: UUID
    conversation_id: UUID
    sender_type: str
    content: str
    created_at: datetime
    products: list[MessageProduct] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def _products_from_metadata(cls, data: Any) -> Any:
        """Expose only the product cards from the stored message metadata.

        The rest of the metadata (scores, handoff reasons) is internal.
        """

        if isinstance(data, dict):
            fields = data
            metadata = data.get("metadata")
        else:
            # FastAPI may validate straight from a model instance.
            fields = {name: getattr(data, name, None) for name in cls.model_fields}
            metadata = getattr(data, "metadata", None)

        if fields.get("products"):
            return fields

        products = (metadata or {}).get("products") or []
        return {**fields, "products": products}


class CreateMessageResponse(BaseModel):
    customer_message: MessageResponse
    assistant_message: MessageResponse | None = None
    conversation_status: ConversationStatus
