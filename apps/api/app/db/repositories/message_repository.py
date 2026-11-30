from uuid import UUID

from app.db.models.message import Message, Sender_Type

from supabase import AsyncClient

MESSAGES_TABLE = "messages"


class MessageRepository:
    def __init__(self, client: AsyncClient) -> None:
        self.client = client

    async def create(
        self, conversation_id: UUID, sender_type: Sender_Type, content: str
    ) -> Message:
        response = (
            await self.client.table(MESSAGES_TABLE)
            .insert(
                {
                    "conversation_id": str(conversation_id),
                    "sender_type": sender_type,
                    "content": content,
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
