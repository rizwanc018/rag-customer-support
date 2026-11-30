from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel


class Conversation(BaseModel):
    id: UUID
    visitor_session_id: UUID
    customer_id: UUID | None
    status: Literal[
        "ai_active",
        "waiting_for_human",
        "assigned",
        "human_active",
        "resolved",
        "closed",
    ]
    assigned_agent_id: UUID | None
    created_at: datetime
    updated_at: datetime
