import asyncio
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.main import app

# TEST_MESSAGES = [
#     "Show me men's running shoes under ₹2,000.",
#     "Do you have blue cotton shirts between ₹500 and ₹1,500?",
#     "What is your return policy?",
#     "Can I return a product without its original packaging if I received it damaged?",
#     "Is the Nike Air Max currently in stock in UK size 9?",
#     "I want to speak to a human support agent.",
#     "I need something good.",
#     "Can you help me write a Python program?",
#     "I want a blue shirt and I also want to know your return policy.",
#     "Show me products below ₹500.",
# ]


TEST_MESSAGES = [
    "Is the Nike Air Max currently in stock in UK size 9?",
]


async def main() -> None:
    async with app.router.lifespan_context(app):
        rag_service = app.state.rag_service

        for message in TEST_MESSAGES:
            print("\n" + "=" * 70)
            print(f"Customer: {message}")

            start = time.perf_counter()

            result = await rag_service.process_message(message)

            elapsed = time.perf_counter() - start

            print("\nRAG Response:")
            print(result.model_dump_json(indent=2))

            print(f"\nProcessing time: {elapsed:.2f} seconds")


if __name__ == "__main__":
    asyncio.run(main())
