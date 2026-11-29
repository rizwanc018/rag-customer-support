from fastapi import Request

from supabase import AsyncClient


def get_supabase(request: Request) -> AsyncClient:
    return request.app.state.supabase
