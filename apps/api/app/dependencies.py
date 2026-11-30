from typing import Annotated

from fastapi import Cookie, Depends, HTTPException, Request, status

from app.db.repositories.conversation_repository import ConversationRepository
from app.db.repositories.message_repository import MessageRepository
from app.db.repositories.visitor_session_repository import (
    VisitorSession,
    VisitorSessionRepository,
)
from app.services.conversation_service import ConversationService
from app.services.message_service import MessageService
from app.services.visitor_session_service import VisitorSessionService
from supabase import AsyncClient


def get_supabase(request: Request) -> AsyncClient:
    return request.app.state.supabase


def get_visitor_session_service(
    supabase: Annotated[AsyncClient, Depends(get_supabase)],
) -> VisitorSessionService:
    repository = VisitorSessionRepository(supabase)
    return VisitorSessionService(repository)


async def get_current_visitor_session(
    service: Annotated[VisitorSessionService, Depends(get_visitor_session_service)],
    visitor_session: Annotated[str | None, Cookie(alias="visitor_session")] = None,
) -> VisitorSession:

    if not visitor_session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Visitor session required"
        )

    session = await service.validate_session(visitor_session)
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired visitor session",
        )
    return session


def get_conversation_service(
    supabase: Annotated[AsyncClient, Depends(get_supabase)],
) -> ConversationService:
    repository = ConversationRepository(supabase)
    return ConversationService(repository)


def get_message_service(
    supabase: Annotated[AsyncClient, Depends(get_supabase)],
) -> MessageService:
    message_repository = MessageRepository(supabase)
    conversation_repository = ConversationRepository(supabase)
    return MessageService(
        message_repository=message_repository,
        conversation_repository=conversation_repository,
    )
