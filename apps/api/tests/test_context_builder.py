"""Unit tests for build_context, using an in-memory fake of the Supabase client."""

import asyncio
from types import SimpleNamespace
from typing import Any

import pytest
from app.retrieval.context_builder import build_context


class FakeQuery:
    """Supports the query chain used by the repository: select/eq/in_/execute."""

    def __init__(self, rows: list[dict[str, Any]]) -> None:
        self.rows = rows

    def select(self, _columns: str) -> "FakeQuery":
        return self

    def eq(self, column: str, value: Any) -> "FakeQuery":
        return FakeQuery([row for row in self.rows if row[column] == value])

    def in_(self, column: str, values: list[Any]) -> "FakeQuery":
        return FakeQuery([row for row in self.rows if row[column] in values])

    async def execute(self) -> SimpleNamespace:
        return SimpleNamespace(data=self.rows)


class FakeSupabase:
    def __init__(self, products: list[dict[str, Any]]) -> None:
        self.products = products

    def table(self, name: str) -> FakeQuery:
        assert name == "products"
        return FakeQuery(self.products)


PRODUCTS = [
    {"id": "shoe", "is_active": True, "price_paise": 249900},
    {"id": "shirt", "is_active": True, "price_paise": 99905},
    {"id": "retired", "is_active": False, "price_paise": 50000},
]


def result(source_type: str, source_id: str, text: str) -> dict[str, Any]:
    return {
        "source_type": source_type,
        "source_id": source_id,
        "text": text,
        "distance": 0.25,
    }


def run_build_context(
    retrieval_results: list[dict[str, Any]],
    include_prices: bool = False,
) -> dict[str, Any]:
    return asyncio.run(
        build_context(
            retrieval_results,
            supabase=FakeSupabase(PRODUCTS),  # type: ignore
            include_prices=include_prices,
        )
    )


@pytest.mark.parametrize("include_prices", [False, True])
def test_inactive_products_never_appear(include_prices: bool) -> None:
    context = run_build_context(
        [
            result("product", "retired", "Retired sandal"),
            result("product", "shoe", "Running shoe"),
        ],
        include_prices=include_prices,
    )

    assert "Retired sandal" not in context["context_text"]
    assert "500.00" not in context["context_text"]
    assert [source["source_id"] for source in context["sources"]] == ["shoe"]


def test_active_products_appear_with_prices() -> None:
    context = run_build_context(
        [
            result("product", "shoe", "Running shoe"),
            result("product", "shirt", "Cotton shirt"),
        ],
        include_prices=True,
    )

    assert context["context_text"] == (
        "[S1] PRODUCT\nRunning shoe\nCurrent price: ₹2,499.00"
        "\n\n"
        "[S2] PRODUCT\nCotton shirt\nCurrent price: ₹999.05"
    )


def test_prices_are_omitted_by_default() -> None:
    context = run_build_context([result("product", "shoe", "Running shoe")])

    assert context["context_text"] == "[S1] PRODUCT\nRunning shoe"


@pytest.mark.parametrize("include_prices", [False, True])
def test_faqs_appear_unchanged(include_prices: bool) -> None:
    text = "Question: Can I return shoes?\nAnswer: Yes, within 7 days."

    context = run_build_context(
        [result("faq", "returns", text)],
        include_prices=include_prices,
    )

    assert context["context_text"] == f"[S1] FAQ\n{text}"
    assert context["sources"] == [
        {
            "reference": "S1",
            "source_id": "returns",
            "source_type": "faq",
            "distance": 0.25,
        }
    ]


def test_references_stay_sequential_after_removing_inactive_products() -> None:
    context = run_build_context(
        [
            result("product", "shoe", "Running shoe"),
            result("product", "retired", "Retired sandal"),
            result("faq", "returns", "Return policy"),
            result("product", "retired", "Retired sandal, second chunk"),
            result("product", "shirt", "Cotton shirt"),
        ]
    )

    assert [
        (source["reference"], source["source_id"]) for source in context["sources"]
    ] == [("S1", "shoe"), ("S2", "returns"), ("S3", "shirt")]
    assert context["context_text"] == (
        "[S1] PRODUCT\nRunning shoe"
        "\n\n"
        "[S2] FAQ\nReturn policy"
        "\n\n"
        "[S3] PRODUCT\nCotton shirt"
    )


@pytest.mark.parametrize("include_prices", [False, True])
def test_empty_retrieval_result(include_prices: bool) -> None:
    context = run_build_context([], include_prices=include_prices)

    assert context == {"context_text": "", "sources": []}
