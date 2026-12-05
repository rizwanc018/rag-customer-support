import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import asyncio

from app.llm.openai_client import create_openai_client
from app.services.query_understanding_service import (
    QueryUnderstandingService,
)

# TEST_MESSAGES = [
#     "Show me men's running shoes under ₹2,000.",
#     "Do you have blue cotton shirts between ₹500 and ₹1,500?",
#     "What is your return policy?",
#     "I want to speak to a human support agent.",
#     "I need something good.",
#     "Can you help me write a Python program?",
#     "Can I return a product after 7 days?",
#     "Do you have any products?",
#     "Show me shoes between ₹1,000 and ₹1,000.",
#     "Show me products below ₹500.",
#     "Do you have affordable men's shirts?",
#     "I want a blue shirt and I also want to know your return policy.",
# ]

TEST_MESSAGES = [
    "Do you have blue cotton shirts between ₹500 and ₹1,500?",
    "I want a blue shirt and I also want to know your return policy.",
]


async def main():
    client = create_openai_client()

    try:
        service = QueryUnderstandingService(
            openai_client=client,
        )

        for message in TEST_MESSAGES:
            print("\n" + "=" * 70)
            print(f"Customer: {message}")

            result = await service.understand(message)

            print("\nQuery Understanding:")
            print(result.model_dump_json(indent=2))

    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
