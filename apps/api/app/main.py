from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.chat import router as chat_router
from app.db.supabase import create_supabase_client
from app.dependencies import get_supabase
from supabase import AsyncClient


@asynccontextmanager
async def lifespan(app: FastAPI):
    supabase = await create_supabase_client()
    app.state.supabase = supabase

    try:
        yield
    finally:
        await supabase.remove_all_channels()
        await supabase.postgrest.aclose()


app = FastAPI(
    title="RAG Customer Support API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health/live")
async def health_check():
    return {
        "status": "ok",
    }


@app.get("/health/ready")
async def readiness_check(
    supabase: Annotated[AsyncClient, Depends(get_supabase)],
):
    try:
        await supabase.table("visitor_sessions").select("id").limit(1).execute()
        return {"status": "ready", "database": "connected"}
    except Exception:
        raise HTTPException(status_code=503, detail="Database unavailable")


app.include_router(chat_router, prefix="/api/v1")
