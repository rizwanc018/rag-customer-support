from uuid import UUID

from app.db.models.agent import Agent

from supabase import AsyncClient


class AgentRepository:
    def __init__(self, client: AsyncClient) -> None:
        self.client = client

    async def get_by_id(self, agent_id: UUID) -> Agent | None:
        response = await (
            self.client.table("agents")
            .select("*")
            .eq("id", str(agent_id))
            .limit(1)
            .execute()
        )

        if not response.data:
            return None

        return Agent.model_validate(response.data[0])
