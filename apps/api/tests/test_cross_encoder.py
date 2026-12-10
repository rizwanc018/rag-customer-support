import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from statistics import mean
from time import perf_counter

from sentence_transformers import CrossEncoder

model = CrossEncoder(
    "cross-encoder/ms-marco-MiniLM-L6-v2",
    device="cpu",
    max_length=512,
)
query = "What is your return policy?"

documents = [
    "You can return unused products within 30 days.",
    "Refunds are processed within 5–7 business days.",
    "Orders are delivered within 3–5 business days.",
    "You can exchange products for a different size.",
    "We accept UPI, credit cards and cash on delivery.",
]

pairs = [(query, document) for document in documents]

# Warm-up: the first call pays one-time costs (lazy init, allocator, caches)
scores = model.predict(pairs)

# Timed runs: only predict() is inside the timer (model load/download excluded)
runs = 20
latencies_ms = []
for _ in range(runs):
    start = perf_counter()
    scores = model.predict(pairs, batch_size=len(pairs), show_progress_bar=False)
    latencies_ms.append((perf_counter() - start) * 1000)

print(
    f"{len(pairs)} pairs, batch latency over {runs} runs: "
    f"mean={mean(latencies_ms):.1f} ms, "
    f"min={min(latencies_ms):.1f} ms, "
    f"median={sorted(latencies_ms)[runs // 2]:.1f} ms, "
    f"max={max(latencies_ms):.1f} ms"
)
print(f"Per pair: {mean(latencies_ms) / len(pairs):.1f} ms\n")


for document, score in zip(documents, scores):
    print(f"{float(score):.4f} | {document}")
