import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.db.lancedb_client import create_lancedb_connection, get_knowledge_table

db = create_lancedb_connection()
table = get_knowledge_table(db)
print(list(db.list_tables()))
print(table.name)
# print(table.schema)

rows = (
    table.search()
    .where("source_type = 'product'")
    .select(["id", "attributes"])
    .limit(5)
    .to_list()
)

for row in rows:
    print(row)
