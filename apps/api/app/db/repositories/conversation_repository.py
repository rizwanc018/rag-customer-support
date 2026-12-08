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

    async def list_waiting(
        self, limit: int = 50, offset: int = 0
    ) -> list[Conversation]:
        response = await (
            self.client.table(CONVERSATIONS_TABLE)
            .select("*")
            .eq("status", "waiting_for_human")
            .is_("assigned_agent_id", "null")
            .order("updated_at")
            .order("id")
            .range(offset, offset + limit - 1)
            .execute()
        )

        return [Conversation.model_validate(item) for item in response.data]

    async def list_by_agent(
        self, agent_id: UUID, limit: int = 50, offset: int = 0
    ) -> list[Conversation]:
        response = await (
            self.client.table(CONVERSATIONS_TABLE)
            .select("*")
            .eq("assigned_agent_id", str(agent_id))
            .order("updated_at", desc=True)
            .order("id", desc=True)
            .range(offset, offset + limit - 1)
            .execute()
        )

        return [Conversation.model_validate(item) for item in response.data]

    async def get_by_id_for_agent(
        self, conversation_id: UUID, agent_id: UUID
    ) -> Conversation | None:
        response = await (
            self.client.table(CONVERSATIONS_TABLE)
            .select("*")
            .eq("id", str(conversation_id))
            .or_(
                f"assigned_agent_id.eq.{agent_id},"
                "and(status.eq.waiting_for_human,"
                "assigned_agent_id.is.null)"
            )
            .limit(1)
            .execute()
        )

        if not response.data:
            return None

        return Conversation.model_validate(response.data[0])

    async def assign_to_agent(
        self, conversation_id: UUID, agent_id: UUID
    ) -> Conversation | None:
        response = await (
            self.client.table(CONVERSATIONS_TABLE)
            .update(
                {
                    "assigned_agent_id": str(agent_id),
                    "status": "assigned",
                }
            )
            .eq("id", str(conversation_id))
            .eq("status", "waiting_for_human")
            .is_("assigned_agent_id", "null")
            .execute()
        )

        if not response.data:
            return None

        return Conversation.model_validate(response.data[0])

    async def activate_human_support(
        self, conversation_id: UUID, agent_id: UUID
    ) -> Conversation | None:
        response = await (
            self.client.table(CONVERSATIONS_TABLE)
            .update({"status": "human_active"})
            .eq("id", str(conversation_id))
            .eq("assigned_agent_id", str(agent_id))
            .eq("status", "assigned")
            .execute()
        )

        if not response.data:
            return None

        return Conversation.model_validate(response.data[0])

    async def resolve_conversation(
        self, conversation_id: UUID, agent_id: UUID
    ) -> Conversation | None:
        response = await (
            self.client.table(CONVERSATIONS_TABLE)
            .update({"status": "resolved"})
            .eq("id", str(conversation_id))
            .eq("assigned_agent_id", str(agent_id))
            .in_("status", ["assigned", "human_active"])
            .execute()
        )

        if not response.data:
            return None

        return Conversation.model_validate(response.data[0])
