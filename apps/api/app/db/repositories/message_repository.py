from typing import Any
from uuid import UUID

from app.db.models.message import Message, Sender_Type

from supabase import AsyncClient

MESSAGES_TABLE = "messages"


class MessageRepository:
    def __init__(self, client: AsyncClient) -> None:
        self.client = client

    async def create(
        self,
        conversation_id: UUID,
        sender_type: Sender_Type,
        content: str,
        *,
        metadata: dict[str, Any] | None = None,
    ) -> Message:
        response = (
            await self.client.table(MESSAGES_TABLE)
            .insert(
                {
                    "conversation_id": str(conversation_id),
                    "sender_type": sender_type,
                    "content": content,
                    "metadata": metadata if metadata is not None else {},
                }
            )
            .select("*")
            .execute()
        )
        if not response.data:
            raise RuntimeError("Failed to create message")

        return Message.model_validate(response.data[0])

    async def list_by_conversation(
        self, conversation_id: UUID, limit: int = 50, offset: int = 0
    ) -> list[Message]:
        response = (
            await self.client.table(MESSAGES_TABLE)
            .select("*")
            .eq("conversation_id", str(conversation_id))
            .order("created_at", desc=True)
            .range(offset, offset + limit - 1)
            .execute()
        )

        return [Message.model_validate(item) for item in reversed(response.data)]

    async def list_recent_for_history(
        self,
        conversation_id: UUID,
        limit: int = 10,
        exclude_message_id: UUID | None = None,
    ) -> list[Message]:
        if limit < 1:
            raise ValueError("History limit must be positive")

        query = (
            self.client.table(MESSAGES_TABLE)
            .select("*")
            .eq("conversation_id", str(conversation_id))
            .in_("sender_type", ["customer", "assistant"])
            .or_("metadata->>is_fallback.is.null,metadata->>is_fallback.neq.true")
        )

        if exclude_message_id is not None:
            query = query.neq("id", str(exclude_message_id))

        response = await query.order("created_at", desc=True).limit(limit).execute()

        return [Message.model_validate(item) for item in reversed(response.data)]
