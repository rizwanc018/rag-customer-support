from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

ConversationStatus = Literal[
    "ai_active",
    "waiting_for_human",
    "assigned",
    "human_active",
    "resolved",
    "closed",
]


class Conversation(BaseModel):
    id: UUID
    visitor_session_id: UUID
    customer_id: UUID | None
    status: ConversationStatus
    assigned_agent_id: UUID | None
    created_at: datetime
    updated_at: datetime
