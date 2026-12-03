from contextlib import asynccontextmanager
from typing import Annotated

import httpx
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from postgrest.exceptions import APIError

from app.api.v1.chat import router as chat_router
from app.db.lancedb_client import create_lancedb_connection, open_knowledge_table
from app.db.supabase import create_supabase_client
from app.dependencies import get_rag_service, get_supabase
from app.ingestion.embedding_service import EmbeddingService
from app.retrieval.retrieval_service import RetrievalService
from app.services.rag_services import RAGService
from supabase import AsyncClient


@asynccontextmanager
async def lifespan(app: FastAPI):
    supabase = None
    lancedb = None

    try:
        supabase = await create_supabase_client()
        app.state.supabase = supabase

        embedding_service = EmbeddingService()
        app.state.embedding_service = embedding_service

        lancedb = create_lancedb_connection()
        app.state.lancedb = lancedb

        knowledge_table = open_knowledge_table(lancedb)
        app.state.knowledge_table = knowledge_table

        retrieval_service = RetrievalService(
            embedding_service=embedding_service, knowledge_table=knowledge_table
        )
        app.state.retrieval_service = retrieval_service

        rag_service = RAGService(retrieval_service=retrieval_service, supabase=supabase)
        app.state.rag_service = rag_service

        yield
    finally:
        if supabase is not None:
            await supabase.remove_all_channels()
            await supabase.postgrest.aclose()

        if lancedb is not None:
            lancedb.close()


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
    except (APIError, httpx.HTTPError) as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc


app.include_router(chat_router, prefix="/api/v1")
