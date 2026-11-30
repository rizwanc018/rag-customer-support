from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

Sender_Type = Literal[
    "customer",
    "assistant",
    "agent",
    "system",
]


class Message(BaseModel):
    id: UUID
    conversation_id: UUID
    sender_type: Sender_Type
    content: str
    metadata: dict
    created_at: datetime
