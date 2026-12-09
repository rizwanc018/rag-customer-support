import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.db.lancedb_client import (
    create_lancedb_connection,
    open_knowledge_table,
)

db = create_lancedb_connection()
table = open_knowledge_table(db)

results = (
    table.search(
        "Nike Air Max",
        query_type="fts",
    )
    .limit(5)
    .select(
        [
            "id",
            "source_type",
            "text",
        ]
    )
    .to_list()
)

for result in results:
    print(result)

print("-" * 10)

results = (
    table.search(
        "return policy",
        query_type="fts",
    )
    .where(
        "source_type = 'faq'",
        prefilter=True,
    )
    .limit(5)
    .to_list()
)

for result in results:
    print(result["text"])
    print("Score:", result["_score"])
    print()

db.close()
