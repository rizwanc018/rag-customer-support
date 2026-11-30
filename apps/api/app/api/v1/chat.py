from typing import Annotated
from uuid import UUID

from app.config import settings
from app.db.repositories.visitor_session_repository import VisitorSession
from app.dependencies import (
    get_conversation_service,
    get_current_visitor_session,
    get_visitor_session_service,
)
from app.schema.chat import CreateSessionResponse
from app.services.conversation_service import ConversationService
from app.services.visitor_session_service import VisitorSessionService
from fastapi import APIRouter, Depends, HTTPException, Response, status

router = APIRouter(prefix="/chat", tags=["Chat"])

SESSION_COOKIE_NAME = "visitor_session"
SESSION_MAX_AGE = 10 * 24 * 60 * 60

VisitorSessionServiceDep = Annotated[
    VisitorSessionService, Depends(get_visitor_session_service)
]


@router.post(
    "/sessions",
    response_model=CreateSessionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_visitor_session(response: Response, service: VisitorSessionServiceDep):
    session = await service.create_session()

    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=session.token,
        httponly=True,
        secure=settings.APP_ENV == "production",
        samesite="lax",
        max_age=SESSION_MAX_AGE,
        path="/",
    )

    return CreateSessionResponse(
        session_id=session.id,
        expires_at=session.expires_at,
    )


@router.post("/conversations", status_code=status.HTTP_201_CREATED)
async def create_conversation(
    current_visitor: Annotated[VisitorSession, Depends(get_current_visitor_session)],
    service: Annotated[ConversationService, Depends(get_conversation_service)],
):
    return await service.create_conversation(
        visitor_session_id=current_visitor.id,
    )


@router.get("/conversations/{conversation_id}")
async def get_conversation(
    conversation_id: UUID,
    current_visitor: Annotated[VisitorSession, Depends(get_current_visitor_session)],
    service: Annotated[ConversationService, Depends(get_conversation_service)],
):
    conversation = await service.get_conversation(
        conversation_id=conversation_id, visitor_session_id=current_visitor.id
    )

    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found"
        )

    return conversation
