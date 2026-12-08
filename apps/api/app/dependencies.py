from typing import Annotated
from uuid import UUID

from fastapi import Cookie, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.db.models.agent import Agent
from app.db.repositories.agent_repository import AgentRepository
from app.db.repositories.conversation_repository import ConversationRepository
from app.db.repositories.message_repository import MessageRepository
from app.db.repositories.visitor_session_repository import (
    VisitorSession,
    VisitorSessionRepository,
)
from app.ingestion.embedding_service import EmbeddingService
from app.retrieval.retrieval_service import RetrievalService
from app.services.conversation_service import ConversationService
from app.services.message_service import MessageService
from app.services.rag_service import RAGService
from app.services.visitor_session_service import VisitorSessionService
from supabase import AsyncClient, AuthApiError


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


def get_rag_service(request: Request) -> RAGService:
    return request.app.state.rag_service


def get_message_service(
    supabase: Annotated[AsyncClient, Depends(get_supabase)],
    rag_service: Annotated[RAGService, Depends(get_rag_service)],
) -> MessageService:
    message_repository = MessageRepository(supabase)
    conversation_repository = ConversationRepository(supabase)
    return MessageService(
        message_repository=message_repository,
        conversation_repository=conversation_repository,
        rag_service=rag_service,
    )


def get_embedding_service(request: Request) -> EmbeddingService:
    return request.app.state.embedding_service


def get_retrieval_service(request: Request) -> RetrievalService:
    return request.app.state.retrieval_service


bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_agent(
    supabase: Annotated[AsyncClient, Depends(get_supabase)],
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
) -> Agent:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Agent authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        response = await supabase.auth.get_user(credentials.credentials)
    except AuthApiError as exc:
        if exc.status not in (400, 401, 403):
            raise

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    if response is None or response.user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid access token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    repository = AgentRepository(supabase)

    agent = await repository.get_by_id(UUID(str(response.user.id)))

    if agent is None or not agent.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Agent access denied",
        )

    return agent
