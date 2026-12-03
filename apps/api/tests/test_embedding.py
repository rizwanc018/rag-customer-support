import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from app.ingestion.embedding_service import EmbeddingService

embedding_service = EmbeddingService()

query_vector = embedding_service.embed_query(
    query="Do you have comfortable running shoes for men?"
)

print(len(query_vector))
