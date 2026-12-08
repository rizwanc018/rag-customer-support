from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class Agent(BaseModel):
    id: UUID
    name: str
    is_active: bool
    created_at: datetime
