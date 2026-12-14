import logging
from collections.abc import Awaitable, Callable
from typing import Any
from uuid import UUID

from app.config import settings
from app.db.models.conversation import ConversationStatus
from app.db.models.message import Message
from app.db.repositories.conversation_repository import ConversationRepository
from app.db.repositories.message_repository import MessageRepository
from app.exceptions.conversation import (
    ConversationNotAcceptingMessagesError,
    ConversationNotFoundError,
)
from app.exceptions.rag import RAGError
from app.llm.history import build_conversation_history
from app.llm.schemas.conversation_history import ConversationMessage
from app.schema.message_result import CreateMessageResult
from app.services.rag_fallback_services import get_rag_fallback_message
from app.services.rag_service import ProductCallback, RAGService, StatusCallback

logger = logging.getLogger(__name__)

CUSTOMER_MESSAGE_ALLOWED_STATUSES = frozenset(
    {
        "ai_active",
        "waiting_for_human",
        "assigned",
        "human_active",
    }
)


class MessageService:
    def __init__(
        self,
        message_repository: MessageRepository,
        conversation_repository: ConversationRepository,
        rag_service: RAGService,
    ) -> None:
        self.message_repository = message_repository
        self.conversation_repository = conversation_repository
        self.rag_service = rag_service

    async def _load_conversation_history(
        self,
        conversation_id: UUID,
        exclude_message_id: UUID,
    ) -> list[ConversationMessage]:

        recent_messages = await self.message_repository.list_recent_for_history(
            conversation_id=conversation_id,
            limit=settings.RAG_HISTORY_MAX_MESSAGES,
            exclude_message_id=exclude_message_id,
        )

        return build_conversation_history(recent_messages)

    async def create_customer_message(
        self,
        conversation_id: UUID,
        visitor_session_id: UUID,
        content: str,
        *,
        on_token: Callable[[str], Awaitable[None]] | None = None,
        on_status: StatusCallback | None = None,
        on_product: ProductCallback | None = None,
    ) -> CreateMessageResult:
        conversation = await self.conversation_repository.get_by_id_for_visitor(
            conversation_id=conversation_id, visitor_session_id=visitor_session_id
        )

        if conversation is None:
            raise ConversationNotFoundError

        if conversation.status not in CUSTOMER_MESSAGE_ALLOWED_STATUSES:
            raise ConversationNotAcceptingMessagesError

        customer_message = await self.message_repository.create(
            conversation_id=conversation_id,
            sender_type="customer",
            content=content,
        )

        if conversation.status != "ai_active":
            conversation_status = await self._get_latest_conversation_status(
                conversation_id=conversation_id,
                visitor_session_id=visitor_session_id,
            )

            return CreateMessageResult(
                customer_message=customer_message,
                assistant_message=None,
                conversation_status=conversation_status,
            )

        history = await self._load_conversation_history(
            conversation_id=conversation_id,
            exclude_message_id=customer_message.id,
        )

        metadata: dict[str, Any] = {
            "reply_to_message_id": str(customer_message.id),
        }

        needs_human_handoff = False

        try:
            rag_response = await self.rag_service.process_message(
                customer_message=customer_message.content,
                conversation_history=history,
                on_token=on_token,
                on_status=on_status,
                on_product=on_product,
            )

            assistant_content = rag_response.answer
            needs_human_handoff = rag_response.needs_human_handoff

            metadata.update(
                {
                    "is_fallback": False,
                    "intent": rag_response.intent,
                    "sources": [
                        source.model_dump(mode="json")
                        for source in rag_response.sources
                    ],
                    "products": [
                        product.model_dump(mode="json")
                        for product in rag_response.products
                    ],
                    "needs_human_handoff": (rag_response.needs_human_handoff),
                    "handoff_reason": rag_response.handoff_reason,
                }
            )

        except RAGError as exc:
            logger.warning(
                "RAG processing failed: conversation_id=%s message_id=%s error_type=%s",
                conversation_id,
                customer_message.id,
                type(exc).__name__,
            )

            assistant_content = get_rag_fallback_message(exc)

            metadata.update(
                {
                    "is_fallback": True,
                    "error_type": type(exc).__name__,
                }
            )

        assistant_message = await self.message_repository.create(
            conversation_id=conversation_id,
            sender_type="assistant",
            content=assistant_content,
            metadata=metadata,
        )

        if needs_human_handoff:
            updated_conversation = (
                await self.conversation_repository.request_human_handoff(
                    conversation_id=conversation_id,
                    visitor_session_id=visitor_session_id,
                )
            )

            if updated_conversation is not None:
                logger.info(
                    "Human handoff requested: conversation_id=%s",
                    conversation_id,
                )
            else:
                logger.warning(
                    "Human handoff transition not applied: conversation_id=%s",
                    conversation_id,
                )

        conversation_status = await self._get_latest_conversation_status(
            conversation_id=conversation_id,
            visitor_session_id=visitor_session_id,
        )

        return CreateMessageResult(
            customer_message=customer_message,
            assistant_message=assistant_message,
            conversation_status=conversation_status,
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

    async def _get_latest_conversation_status(
        self,
        conversation_id: UUID,
        visitor_session_id: UUID,
    ) -> ConversationStatus:

        conversation = await self.conversation_repository.get_by_id_for_visitor(
            conversation_id=conversation_id,
            visitor_session_id=visitor_session_id,
        )

        if conversation is None:
            raise ConversationNotFoundError

        return conversation.status

    async def get_agent_conversation_messages(
        self, conversation_id: UUID, agent_id: UUID, limit: int = 50, offset: int = 0
    ) -> list[Message]:

        conversation = await self.conversation_repository.get_by_id_for_agent(
            conversation_id=conversation_id,
            agent_id=agent_id,
        )

        if conversation is None:
            raise ConversationNotFoundError

        return await self.message_repository.list_by_conversation(
            conversation_id=conversation_id,
            limit=limit,
            offset=offset,
        )

    AGENT_MESSAGE_ALLOWED_STATUSES = frozenset({"assigned", "human_active"})

    async def create_agent_message(
        self,
        conversation_id: UUID,
        agent_id: UUID,
        content: str,
    ) -> Message:
        conversation = await self.conversation_repository.get_by_id_for_agent(
            conversation_id=conversation_id,
            agent_id=agent_id,
        )

        if conversation is None:
            raise ConversationNotFoundError

        if (
            conversation.assigned_agent_id != agent_id
            or conversation.status not in self.AGENT_MESSAGE_ALLOWED_STATUSES
        ):
            raise ConversationNotAcceptingMessagesError

        agent_message = await self.message_repository.create(
            conversation_id=conversation_id,
            sender_type="agent",
            content=content,
            metadata={"agent_id": str(agent_id)},
        )

        if conversation.status == "assigned":
            await self.conversation_repository.activate_human_support(
                conversation_id=conversation_id,
                agent_id=agent_id,
            )

        return agent_message
