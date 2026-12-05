import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.retrieval.vector_search import build_metadata_filter

filter = build_metadata_filter(
    filters={"gender": "Men"},
    max_price_paise=200000,
)
print(filter)
print()

filter = build_metadata_filter(
    filters={"gender": "Men"},
    min_price_paise=50000,
    max_price_paise=200000,
)
print(filter)
