import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.db.lancedb_client import (
    create_lancedb_connection,
    open_knowledge_table,
)
from app.ingestion.embedding_service import EmbeddingService
from app.retrieval.result_formatter import format_retrieval_results
from app.retrieval.vector_search import hybrid_search_knowledge

db = create_lancedb_connection()
table = open_knowledge_table(db)

embedding_service = EmbeddingService()

query = "Nike Air Max"
query_vector = embedding_service.embed_query(query)

results = hybrid_search_knowledge(
    table=table,
    query_text=query,
    query_vector=query_vector,
    top_k=5,
    filters={"source_type": "product"},
)

for result in format_retrieval_results(results):
    print(result["text"])
    print("Distance:", result["distance"])
    print("FTS score:", result["fts_score"])
    print("Relevance score:", result["relevance_score"])
    print("-" * 50)

print()
print("*" * 10)
query = "men's running shoes"

results = hybrid_search_knowledge(
    table=table,
    query_text=query,
    query_vector=embedding_service.embed_query(query),
    top_k=5,
    filters={
        "source_type": "product",
        "category": "Footwear",
        "gender": "Men",
    },
    max_price_paise=200000,
)

for result in format_retrieval_results(results):
    print(result)


from app.db.lancedb_client import (
    create_lancedb_connection,
    open_knowledge_table,
)

db = create_lancedb_connection()
table = open_knowledge_table(db)

results = (
    table.search("zirconpilot", query_type="fts")
    .select(["id", "text", "_score"])
    .limit(5)
    .to_list()
)

print(results)
