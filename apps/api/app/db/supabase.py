from app.config import settings
from supabase import AsyncClient, acreate_client


async def create_supabase_client() -> AsyncClient:
    return await acreate_client(
        str(settings.SUPABASE_URL),
        settings.SUPABASE_SECRET_KEY.get_secret_value(),
    )
