from datetime import datetime
from uuid import UUID

from app.db.models.conversation import ConversationStatus
from pydantic import BaseModel, ConfigDict, Field


class CreateMessageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    content: str = Field(
        min_length=1,
        max_length=5000,
    )


class MessageResponse(BaseModel):
    id: UUID
    conversation_id: UUID
    sender_type: str
    content: str
    created_at: datetime


class CreateMessageResponse(BaseModel):
    customer_message: MessageResponse
    assistant_message: MessageResponse | None = None
    conversation_status: ConversationStatus
