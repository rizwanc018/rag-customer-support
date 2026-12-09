from app.db.lancedb_client import (
    create_lancedb_connection,
    open_knowledge_table,
)


def main() -> None:
    db = create_lancedb_connection()

    try:
        table = open_knowledge_table(db)

        print(f"Knowledge table contains {table.count_rows()} rows")

        table.create_fts_index(
            "text",
            replace=True,
        )

        print("Full-text search index created successfully")

        print("Available indexes:")
        print(table.list_indices())

    finally:
        db.close()


if __name__ == "__main__":
    main()
