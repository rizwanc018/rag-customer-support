import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.llm.schemas.answer_generation import AnswerGeneration
from app.llm.schemas.query_understanding import MetadataFilters, QueryUnderstanding
from app.services.rag_service import RAGService


class StubQueryUnderstanding:
    def __init__(self, understanding: QueryUnderstanding) -> None:
        self.understanding = understanding

    async def understand(self, **_: object) -> QueryUnderstanding:
        return self.understanding


class StubAnswerGeneration:
    async def generate(self, **_: object) -> AnswerGeneration:
        return AnswerGeneration(
            answer="Here you go.",
            source_references=["S1"],
            needs_human_handoff=False,
            handoff_reason=None,
        )


def build_service(understanding: QueryUnderstanding) -> RAGService:
    service = RAGService(
        retrieval_service=SimpleNamespace(),
        supabase=SimpleNamespace(),
        query_understanding_service=StubQueryUnderstanding(understanding),
        answer_generation_service=StubAnswerGeneration(),
    )

    async def fake_retrieve_context(**_: object) -> dict:
        return {
            "context_text": "[S1] Blue shirt",
            "sources": [
                {
                    "reference": "S1",
                    "source_type": "product",
                    "source_id": "00000000-0000-0000-0000-000000000001",
                }
            ],
        }

    service.retrieve_context = fake_retrieve_context  # type: ignore[method-assign]
    return service


def collect_events(service: RAGService) -> list[dict]:
    events: list[dict] = []

    async def on_status(payload: dict) -> None:
        events.append(payload)

    asyncio.run(service.process_message("blue shirt", on_status=on_status))
    return events


def test_status_events_for_product_search():
    service = build_service(
        QueryUnderstanding(
            intent="product_search",
            search_query="blue shirt",
            metadata_filters=MetadataFilters(),
        )
    )

    events = collect_events(service)

    assert [(e["stage"], e["state"]) for e in events] == [
        ("understanding", "started"),
        ("understanding", "done"),
        ("retrieving", "started"),
        ("retrieving", "done"),
        ("generating", "started"),
    ]
    assert events[1]["intent"] == "product_search"
    assert events[1]["search_query"] == "blue shirt"
    assert events[3]["count"] == 1


def test_status_events_skip_retrieval_for_out_of_scope():
    service = build_service(
        QueryUnderstanding(
            intent="out_of_scope",
            metadata_filters=MetadataFilters(),
        )
    )

    events = collect_events(service)

    assert [(e["stage"], e["state"]) for e in events] == [
        ("understanding", "started"),
        ("understanding", "done"),
    ]


def test_process_message_works_without_status_callback():
    service = build_service(
        QueryUnderstanding(
            intent="out_of_scope",
            metadata_filters=MetadataFilters(),
        )
    )

    response = asyncio.run(service.process_message("hello"))

    assert response.intent == "out_of_scope"
