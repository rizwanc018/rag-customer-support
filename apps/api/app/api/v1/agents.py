from typing import Annotated
from uuid import UUID

from app.db.models.agent import Agent
from app.db.models.conversation import Conversation
from app.dependencies import (
    get_conversation_service,
    get_current_agent,
    get_message_service,
)
from app.exceptions.conversation import (
    ConversationNotAcceptingMessagesError,
    ConversationNotFoundError,
)
from app.schema.message import CreateMessageRequest, MessageResponse
from app.services.conversation_service import ConversationService
from app.services.message_service import MessageService
from fastapi import APIRouter, Depends, HTTPException, Query, status

router = APIRouter(
    prefix="/agents",
    tags=["agents"],
)


@router.get("/me", response_model=Agent)
async def get_me(
    agent: Annotated[Agent, Depends(get_current_agent)],
) -> Agent:
    return agent


@router.get("/conversations/waiting", response_model=list[Conversation])
async def list_waiting_conversations(
    agent: Annotated[Agent, Depends(get_current_agent)],
    service: Annotated[ConversationService, Depends(get_conversation_service)],
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[Conversation]:
    return await service.list_waiting_conversations(
        limit=limit,
        offset=offset,
    )


@router.get("/conversations/mine", response_model=list[Conversation])
async def list_my_conversations(
    agent: Annotated[Agent, Depends(get_current_agent)],
    service: Annotated[ConversationService, Depends(get_conversation_service)],
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[Conversation]:
    return await service.list_agent_conversations(
        agent_id=agent.id,
        limit=limit,
        offset=offset,
    )


@router.post("/conversations/{conversation_id}/assign", response_model=Conversation)
async def assign_conversation(
    conversation_id: UUID,
    agent: Annotated[Agent, Depends(get_current_agent)],
    service: Annotated[ConversationService, Depends(get_conversation_service)],
) -> Conversation:
    conversation = await service.assign_conversation(
        conversation_id=conversation_id,
        agent_id=agent.id,
    )

    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Conversation is not available for assignment",
        )

    return conversation


@router.get(
    "/conversations/{conversation_id}/messages",
    response_model=list[MessageResponse],
)
async def get_conversation_messages(
    conversation_id: UUID,
    agent: Annotated[Agent, Depends(get_current_agent)],
    service: Annotated[MessageService, Depends(get_message_service)],
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    try:
        return await service.get_agent_conversation_messages(
            conversation_id=conversation_id,
            agent_id=agent.id,
            limit=limit,
            offset=offset,
        )

    except ConversationNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        ) from exc


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_agent_message(
    conversation_id: UUID,
    payload: CreateMessageRequest,
    agent: Annotated[Agent, Depends(get_current_agent)],
    service: Annotated[MessageService, Depends(get_message_service)],
) -> MessageResponse:
    try:
        message = await service.create_agent_message(
            conversation_id=conversation_id,
            agent_id=agent.id,
            content=payload.content,
        )

        return MessageResponse.model_validate(message.model_dump())

    except ConversationNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        ) from exc

    except ConversationNotAcceptingMessagesError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Conversation is not accepting agent messages",
        ) from exc


@router.post("/conversations/{conversation_id}/resolve", response_model=Conversation)
async def resolve_conversation(
    conversation_id: UUID,
    agent: Annotated[Agent, Depends(get_current_agent)],
    service: Annotated[ConversationService, Depends(get_conversation_service)],
) -> Conversation:
    conversation = await service.resolve_conversation(
        conversation_id=conversation_id,
        agent_id=agent.id,
    )

    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Conversation cannot be resolved",
        )

    return conversation
