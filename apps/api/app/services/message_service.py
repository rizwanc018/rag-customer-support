from uuid import UUID

from app.db.models.message import Message
from app.db.repositories.conversation_repository import ConversationRepository
from app.db.repositories.message_repository import MessageRepository
from app.exceptions.conversation import (
    ConversationNotAcceptingMessagesError,
    ConversationNotFoundError,
)


class MessageService:
    def __init__(
        self,
        message_repository: MessageRepository,
        conversation_repository: ConversationRepository,
    ) -> None:
        self.message_repository = message_repository
        self.conversation_repository = conversation_repository

    async def create_customer_message(
        self, conversation_id: UUID, visitor_session_id: UUID, content: str
    ) -> Message:
        conversation = await self.conversation_repository.get_by_id_for_visitor(
            conversation_id=conversation_id, visitor_session_id=visitor_session_id
        )

        if conversation is None:
            raise ConversationNotFoundError

        if conversation.status not in ("ai_active",):
            raise ConversationNotAcceptingMessagesError

        return await self.message_repository.create(
            conversation_id=conversation_id,
            sender_type="customer",
            content=content,
        )

    async def get_conversation_messages(
        self,
        conversation_id: UUID,
        visitor_session_id: UUID,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Message]:

        conversation = await self.conversation_repository.get_by_id_for_visitor(
            conversation_id=conversation_id,
            visitor_session_id=visitor_session_id,
        )

        if conversation is None:
            raise ConversationNotFoundError

        return await self.message_repository.list_by_conversation(
            conversation_id=conversation_id,
            limit=limit,
            offset=offset,
        )
