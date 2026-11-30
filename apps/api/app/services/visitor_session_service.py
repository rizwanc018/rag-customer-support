import hashlib
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

print(datetime.now(UTC))

from app.db.repositories.visitor_session_repository import (
    VisitorSession,
    VisitorSessionRepository,
)


@dataclass(frozen=True)
class CreatedVisitorSession:
    id: UUID
    token: str
    expires_at: datetime


class VisitorSessionService:
    def __init__(self, repository: VisitorSessionRepository) -> None:
        self.repository = repository

    @staticmethod
    def hash_token(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    async def create_session(self) -> CreatedVisitorSession:
        token = secrets.token_urlsafe(32)

        token_hash = self.hash_token(token)
        expires_at = datetime.now(UTC) + timedelta(days=10)

        session = await self.repository.create(
            token_hash=token_hash,
            expires_at=expires_at,
        )

        return CreatedVisitorSession(
            id=session.id,
            token=token,
            expires_at=session.expires_at,
        )

    async def validate_session(
        self,
        token: str,
    ) -> VisitorSession | None:
        if not token:
            return None

        token_hash = self.hash_token(token)
        session = await self.repository.get_by_token_hash(token_hash)

        if session is None:
            return None

        if session.expires_at <= datetime.now(UTC):
            return None

        return session
