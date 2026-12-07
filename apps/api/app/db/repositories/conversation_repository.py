from uuid import UUID

from app.db.models.conversation import Conversation

from supabase import AsyncClient

CONVERSATIONS_TABLE = "conversations"


class ConversationRepository:
    def __init__(self, client: AsyncClient) -> None:
        self.client = client

    async def create(self, visitor_session_id: UUID) -> Conversation:
        response = (
            await self.client.table(CONVERSATIONS_TABLE)
            .insert({"visitor_session_id": str(visitor_session_id)})
            .select("*")
            .execute()
        )
        if not response.data:
            raise RuntimeError("Failed to create conversation")
        return Conversation.model_validate(response.data[0])

    async def get_by_id_for_visitor(
        self, conversation_id: UUID, visitor_session_id: UUID
    ) -> Conversation | None:
        response = (
            await self.client.table(CONVERSATIONS_TABLE)
            .select("*")
            .eq("id", str(conversation_id))
            .eq("visitor_session_id", str(visitor_session_id))
            .limit(1)
            .execute()
        )
        if not response.data:
            return None
        return Conversation.model_validate(response.data[0])

    async def request_human_handoff(
        self,
        conversation_id: UUID,
        visitor_session_id: UUID,
    ) -> Conversation | None:

        response = await (
            self.client.table(CONVERSATIONS_TABLE)
            .update(
                {
                    "status": "waiting_for_human",
                }
            )
            .eq("id", str(conversation_id))
            .eq("visitor_session_id", str(visitor_session_id))
            .eq("status", "ai_active")
            .execute()
        )

        if not response.data:
            return None

        return Conversation.model_validate(response.data[0])
