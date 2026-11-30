from uuid import UUID

from app.db.models.conversation import Conversation
from app.db.repositories.conversation_repository import ConversationRepository


class ConversationService:
    def __init__(self, repository: ConversationRepository) -> None:
        self.repository = repository

    async def create_conversation(self, visitor_session_id: UUID) -> Conversation:
        return await self.repository.create(visitor_session_id=visitor_session_id)

    async def get_conversation(
        self, conversation_id: UUID, visitor_session_id: UUID
    ) -> Conversation | None:
        return await self.repository.get_by_id_for_visitor(
            conversation_id=conversation_id, visitor_session_id=visitor_session_id
        )
