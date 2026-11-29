from app.config import settings
from supabase import AsyncClient, acreate_client


async def create_supabase_client() -> AsyncClient:
    return await acreate_client(
        str(settings.SUPABASE_URL),
        settings.SUPABASE_SECRET_KEY.get_secret_value(),
    )


# import os

# from dotenv import load_dotenv
# from psycopg import Connection
# from psycopg.rows import DictRow, dict_row

# # Load environment variables from .env
# load_dotenv()

# # Fetch variables
# SUPABASE_URL = os.getenv("SUPABASE_URL")
# if not SUPABASE_URL:
#     raise RuntimeError("SUPABASE_URL is not set")

# # Connect to the database
# connection = Connection[DictRow].connect(
#     SUPABASE_URL, autocommit=True, row_factory=dict_row
# )
