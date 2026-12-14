import asyncio
import json
import logging
from collections.abc import AsyncIterator
from contextlib import suppress
from typing import Annotated
from uuid import UUID

from app.config import settings
from app.db.repositories.visitor_session_repository import VisitorSession
from app.dependencies import (
    get_conversation_service,
    get_current_visitor_session,
    get_message_service,
    get_visitor_session_service,
)
from app.exceptions.conversation import (
    ConversationNotAcceptingMessagesError,
    ConversationNotFoundError,
)
from app.llm.schemas.rag_response import RAGProduct
from app.schema.chat import CreateSessionResponse
from app.schema.message import (
    CreateMessageRequest,
    CreateMessageResponse,
    MessageResponse,
)
from app.services.conversation_service import ConversationService
from app.services.message_service import MessageService
from app.services.visitor_session_service import VisitorSessionService
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from fastapi.responses import StreamingResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["Chat"])

SESSION_COOKIE_NAME = "visitor_session"
SESSION_MAX_AGE = 10 * 24 * 60 * 60


def format_sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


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


async def stream_customer_message(
    service: MessageService,
    conversation_id: UUID,
    visitor_session_id: UUID,
    content: str,
) -> AsyncIterator[str]:

    queue: asyncio.Queue[tuple[str, dict]] = asyncio.Queue()

    async def on_token(token: str) -> None:
        await queue.put(("token", {"text": token}))

    async def on_status(payload: dict) -> None:
        await queue.put(("status", payload))

    async def on_product(product: RAGProduct) -> None:
        await queue.put(("product", {"product": product.model_dump(mode="json")}))

    async def process_message() -> None:
        try:
            result = await service.create_customer_message(
                conversation_id=conversation_id,
                visitor_session_id=visitor_session_id,
                content=content,
                on_token=on_token,
                on_status=on_status,
                on_product=on_product,
            )

            response = CreateMessageResponse.model_validate(result.model_dump())
            await queue.put(("message_complete", response.model_dump(mode="json")))

        except ConversationNotFoundError:
            await queue.put(
                ("error", {"status": 404, "detail": "Conversation not found"})
            )

        except ConversationNotAcceptingMessagesError:
            await queue.put(
                (
                    "error",
                    {"status": 409, "detail": "Conversation is not accepting messages"},
                )
            )

        except Exception:
            logger.exception("Streaming message processing failed")

            await queue.put(
                ("error", {"status": 500, "detail": "Failed to process message"})
            )

    task = asyncio.create_task(process_message())

    try:
        while True:
            event, data = await queue.get()

            yield format_sse(event, data)
            if event in {"message_complete", "error"}:
                break

    finally:
        if not task.done():
            task.cancel()
        with suppress(asyncio.CancelledError):
            await task


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=CreateMessageResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_message(
    conversation_id: UUID,
    payload: CreateMessageRequest,
    current_visitor: Annotated[VisitorSession, Depends(get_current_visitor_session)],
    service: Annotated[MessageService, Depends(get_message_service)],
    stream: bool = Query(default=False),
):
    if stream:
        return StreamingResponse(
            stream_customer_message(
                service=service,
                conversation_id=conversation_id,
                visitor_session_id=current_visitor.id,
                content=payload.content,
            ),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",
            },
        )

    try:
        result = await service.create_customer_message(
            conversation_id=conversation_id,
            visitor_session_id=current_visitor.id,
            content=payload.content,
        )

        return result.model_dump()

    except ConversationNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    except ConversationNotAcceptingMessagesError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.get(
    "/conversations/{conversation_id}/messages", response_model=list[MessageResponse]
)
async def get_messages(
    conversation_id: UUID,
    current_visitor: Annotated[VisitorSession, Depends(get_current_visitor_session)],
    service: Annotated[MessageService, Depends(get_message_service)],
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    try:
        return await service.get_conversation_messages(
            conversation_id=conversation_id,
            visitor_session_id=current_visitor.id,
            limit=limit,
            offset=offset,
        )

    except ConversationNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
