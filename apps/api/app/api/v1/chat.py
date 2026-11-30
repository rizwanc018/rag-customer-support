from typing import Annotated

from app.config import settings
from app.dependencies import get_visitor_session_service
from app.schema.chat import CreateSessionResponse
from app.services.visitor_session_service import VisitorSessionService
from fastapi import APIRouter, Depends, Response, status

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
