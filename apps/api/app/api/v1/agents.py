from typing import Annotated

from app.db.models.agent import Agent
from app.dependencies import get_current_agent
from fastapi import APIRouter, Depends

router = APIRouter(
    prefix="/agents",
    tags=["agents"],
)


@router.get("/me", response_model=Agent)
async def get_me(
    agent: Annotated[Agent, Depends(get_current_agent)],
) -> Agent:
    return agent
