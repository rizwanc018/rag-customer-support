from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from supabase import AsyncClient

VISITOR_SESSION = "visitor_sessions"


class VisitorSession(BaseModel):
    id: UUID
    token_hash: str
    expires_at: datetime
    created_at: datetime


class VisitorSessionRepository:
    def __init__(self, client: AsyncClient) -> None:
        self.client = client

    async def create(self, token_hash: str, expires_at: datetime) -> VisitorSession:
        response = (
            await self.client.table(VISITOR_SESSION)
            .insert({"token_hash": token_hash, "expires_at": expires_at.isoformat()})
            .execute()
        )
        if not response.data:
            raise RuntimeError("Failed to create visitor session")

        return VisitorSession.model_validate(response.data[0])

    async def get_by_token_hash(self, token_hash: str) -> VisitorSession | None:
        response = (
            await self.client.table(VISITOR_SESSION)
            .select("*")
            .eq("token_hash", token_hash)
            .execute()
        )
        if not response.data:
            return None
        return VisitorSession.model_validate(response.data[0])
