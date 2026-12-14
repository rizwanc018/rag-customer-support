"""Product cards: built from retrieved rows, streamed per cited reference, exposed on messages."""

import asyncio
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.api.v1.chat import stream_customer_message
from app.db.models.message import Message
from app.llm.schemas.answer_generation import AnswerGeneration
from app.llm.schemas.query_understanding import MetadataFilters, QueryUnderstanding
from app.llm.schemas.rag_response import RAGProduct
from app.retrieval.context_builder import extract_product_card
from app.schema.message import MessageResponse
from app.services.answer_generation_service import AnswerGenerationService
from app.services.rag_service import RAGService

SHOE_ID = str(uuid4())
SHIRT_ID = str(uuid4())


def retrieval_result(
    text: str, source_id: str = SHOE_ID, price_paise: int | None = 899900
) -> dict:
    return {
        "source_type": "product",
        "source_id": source_id,
        "text": text,
        "category": "footwear",
        "price_paise": price_paise,
    }


def test_product_card_is_read_from_the_retrieved_row():
    card = extract_product_card(
        retrieval_result(
            "Product: Nike Air Max\nCategory: footwear\nDescription: Fast"
        )
    )

    assert card == {
        "id": SHOE_ID,
        "name": "Nike Air Max",
        "category": "footwear",
        "price_paise": 899900,
        "currency": "INR",
    }


def test_product_card_is_skipped_without_name_or_price():
    assert extract_product_card(retrieval_result("Description: no name")) is None
    assert (
        extract_product_card(retrieval_result("Product: X", price_paise=None)) is None
    )


def test_cited_products_follow_citation_order_once_each():
    cards = {
        "S1": extract_product_card(retrieval_result("Product: Nike Air Max")),
        "S2": extract_product_card(retrieval_result("Product: Nike Air Max")),
        "S3": extract_product_card(retrieval_result("Product: Tee", SHIRT_ID)),
        "S4": extract_product_card(retrieval_result("Product: Not cited", str(uuid4()))),
    }

    products = RAGService._cited_products(["S3", "S1", "S2", "S9"], cards)  # type: ignore[arg-type]

    assert [p.name for p in products] == ["Tee", "Nike Air Max"]


def test_only_complete_allowed_references_are_reported():
    allowed = ["S1", "S2", "S10"]
    new = AnswerGenerationService._new_complete_references

    # A half-written "S1..." must not be reported as "S1".
    assert new('{"answer":"hi","source_references":["S2","S1', [], allowed) == ["S2"]
    # Already reported references and unknown ones are skipped.
    assert new('{"answer":"hi","source_references":["S2","S10","S7"', ["S2"], allowed) == [
        "S10"
    ]
    assert new('{"answer":"hi"', [], allowed) == []


class StubUnderstanding:
    async def understand(self, **_: object) -> QueryUnderstanding:
        return QueryUnderstanding(
            intent="product_search",
            search_query="shoes",
            metadata_filters=MetadataFilters(),
        )


class StreamingAnswerGeneration:
    """Reports references while "streaming", like the real service, then returns."""

    def __init__(self) -> None:
        self.events: list[str] = []

    async def generate(self, *, on_reference, **_: object) -> AnswerGeneration:
        for reference in ["S2", "S1", "S3"]:
            await on_reference(reference)
            self.events.append(f"reference {reference}")

        self.events.append("complete")
        return AnswerGeneration(
            answer="Here are two.",
            source_references=["S2", "S1", "S3"],
            needs_human_handoff=False,
            handoff_reason=None,
        )


def test_rag_service_streams_each_cited_product_before_completing():
    generation = StreamingAnswerGeneration()
    service = RAGService(
        retrieval_service=SimpleNamespace(),  # type: ignore[arg-type]
        supabase=SimpleNamespace(),  # type: ignore[arg-type]
        query_understanding_service=StubUnderstanding(),  # type: ignore[arg-type]
        answer_generation_service=generation,  # type: ignore[arg-type]
    )

    async def fake_retrieve_context(**_: object) -> dict:
        results = [
            retrieval_result("Product: Nike Air Max"),
            retrieval_result("Product: Tee", SHIRT_ID),
        ]
        return {
            "context_text": "[S1] ...\n\n[S2] ...\n\n[S3] ...",
            "sources": [
                {"reference": "S1", "source_type": "product", "source_id": SHOE_ID},
                {"reference": "S2", "source_type": "product", "source_id": SHIRT_ID},
                {"reference": "S3", "source_type": "faq", "source_id": str(uuid4())},
            ],
            "products": {
                "S1": extract_product_card(results[0]),
                "S2": extract_product_card(results[1]),
            },
        }

    service.retrieve_context = fake_retrieve_context  # type: ignore[method-assign]

    async def on_product(product: RAGProduct) -> None:
        generation.events.append(f"product {product.name}")

    response = asyncio.run(
        service.process_message("shoes", on_token=None, on_product=on_product)
    )

    assert generation.events == [
        "product Tee",
        "reference S2",
        "product Nike Air Max",
        "reference S1",
        "reference S3",
        "complete",
    ]
    assert [p.name for p in response.products] == ["Tee", "Nike Air Max"]


def test_message_response_exposes_only_products_from_metadata():
    message = Message(
        id=uuid4(),
        conversation_id=uuid4(),
        sender_type="assistant",
        content="Try these.",
        metadata={
            "handoff_reason": "internal",
            "products": [
                {
                    "id": SHOE_ID,
                    "name": "Nike Air Max",
                    "category": "footwear",
                    "price_paise": 899900,
                    "currency": "INR",
                }
            ],
        },
        created_at=datetime.now(UTC),
    )

    response = MessageResponse.model_validate(message.model_dump())

    assert response.products[0].name == "Nike Air Max"
    assert "metadata" not in response.model_dump()


def test_product_events_are_streamed_one_at_a_time():
    class FakeService:
        async def create_customer_message(self, *, on_product, **_):
            for product_id, name in [(SHOE_ID, "Nike Air Max"), (SHIRT_ID, "Tee")]:
                await on_product(
                    RAGProduct(
                        id=product_id,  # type: ignore[arg-type]
                        name=name,
                        category=None,
                        price_paise=99900,
                    )
                )
            raise RuntimeError("stop after products")  # becomes an `error` event

    async def collect() -> list[str]:
        return [
            chunk
            async for chunk in stream_customer_message(
                FakeService(),  # type: ignore[arg-type]
                uuid4(),
                uuid4(),
                "hi",
            )
        ]

    events = asyncio.run(collect())

    assert [event.split("\n", 1)[0] for event in events] == [
        "event: product",
        "event: product",
        "event: error",
    ]
    assert json.loads(events[1].split("data: ", 1)[1])["product"]["name"] == "Tee"
