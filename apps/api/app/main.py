import logging
from contextlib import asynccontextmanager
from typing import Annotated

import httpx
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from postgrest.exceptions import APIError
from redis import RedisError

from app.api.v1.agents import router as agent_router
from app.api.v1.chat import router as chat_router
from app.config import settings
from app.db.lancedb_client import create_lancedb_connection, open_knowledge_table
from app.db.redis_client import create_redis_client
from app.db.semantic_cache_index import ensure_semantic_cache_index
from app.db.supabase import create_supabase_client
from app.dependencies import get_supabase
from app.ingestion.embedding_service import EmbeddingService
from app.llm.openai_client import create_openai_client
from app.observability.mflow_config import configure_mlflow
from app.retrieval.reranking_service import RerankingService
from app.retrieval.retrieval_service import RetrievalService
from app.services.answer_generation_service import AnswerGenerationService
from app.services.query_understanding_service import QueryUnderstandingService
from app.services.rag_service import RAGService
from app.services.semantic_cache_service import SemanticCacheService
from supabase import AsyncClient

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    supabase = None
    lancedb = None
    openai_client = None
    redis_client = None
    semantic_cache_service = None

    try:
        configure_mlflow()

        supabase = await create_supabase_client()
        app.state.supabase = supabase

        openai_client = create_openai_client()
        app.state.openai_client = openai_client

        embedding_service = EmbeddingService()
        app.state.embedding_service = embedding_service

        lancedb = create_lancedb_connection()
        app.state.lancedb = lancedb

        knowledge_table = open_knowledge_table(lancedb)
        app.state.knowledge_table = knowledge_table

        reranking_service = RerankingService()

        retrieval_service = RetrievalService(
            embedding_service=embedding_service,
            knowledge_table=knowledge_table,
            search_mode="hybrid",
            reranking_service=reranking_service,
            rerank_score_threshold=settings.RERANK_SCORE_THRESHOLD,
        )
        app.state.retrieval_service = retrieval_service

        query_understanding_service = QueryUnderstandingService(
            openai_client=openai_client
        )
        app.state.query_understanding_service = query_understanding_service

        answer_generation_service = AnswerGenerationService(openai_client=openai_client)

        redis_client = create_redis_client()
        app.state.redis_client = redis_client

        try:
            await ensure_semantic_cache_index(redis_client)

            semantic_cache_service = SemanticCacheService(
                redis=redis_client,
                embedding_service=embedding_service,
                ttl_seconds=settings.SEMANTIC_CACHE_TTL_SECONDS,
            )
        except RedisError:
            logger.exception("Semantic cache initialization failed")

        app.state.semantic_cache_service = semantic_cache_service

        rag_service = RAGService(
            retrieval_service=retrieval_service,
            supabase=supabase,
            query_understanding_service=query_understanding_service,
            answer_generation_service=answer_generation_service,
            semantic_cache_service=semantic_cache_service,
        )
        app.state.rag_service = rag_service

        yield
    finally:
        if redis_client is not None:
            await redis_client.aclose()

        if supabase is not None:
            await supabase.remove_all_channels()
            await supabase.postgrest.aclose()

        if openai_client is not None:
            await openai_client.close()

        if lancedb is not None:
            lancedb.close()


app = FastAPI(
    title="RAG Customer Support API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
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
app.include_router(agent_router, prefix="/api/v1")
