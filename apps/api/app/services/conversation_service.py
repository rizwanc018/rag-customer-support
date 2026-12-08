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

    async def list_waiting_conversations(
        self, limit: int = 50, offset: int = 0
    ) -> list[Conversation]:
        return await self.repository.list_waiting(
            limit=limit,
            offset=offset,
        )

    async def list_agent_conversations(
        self, agent_id: UUID, limit: int = 50, offset: int = 0
    ) -> list[Conversation]:
        return await self.repository.list_by_agent(
            agent_id=agent_id,
            limit=limit,
            offset=offset,
        )

    async def get_agent_conversation(
        self, conversation_id: UUID, agent_id: UUID
    ) -> Conversation | None:
        return await self.repository.get_by_id_for_agent(
            conversation_id=conversation_id,
            agent_id=agent_id,
        )

    async def assign_conversation(
        self, conversation_id: UUID, agent_id: UUID
    ) -> Conversation | None:
        return await self.repository.assign_to_agent(
            conversation_id=conversation_id,
            agent_id=agent_id,
        )

    async def resolve_conversation(
        self, conversation_id: UUID, agent_id: UUID
    ) -> Conversation | None:
        return await self.repository.resolve_conversation(
            conversation_id=conversation_id,
            agent_id=agent_id,
        )
