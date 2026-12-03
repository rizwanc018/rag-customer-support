import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.lancedb_client import create_lancedb_connection, open_knowledge_table
from tomlkit import table

db = create_lancedb_connection()
table = open_knowledge_table(db)
print(table.name)
