from typing import Annotated

from fastapi import Depends, Request

from app.db.repositories.visitor_session_repository import VisitorSessionRepository
from app.services.visitor_session_service import VisitorSessionService
from supabase import AsyncClient


def get_supabase(request: Request) -> AsyncClient:
    return request.app.state.supabase


SupabaseDep = Annotated[AsyncClient, Depends(get_supabase)]


def get_visitor_session_service(
    supabase: SupabaseDep,
) -> VisitorSessionService:
    repository = VisitorSessionRepository(supabase)
    return VisitorSessionService(repository)
