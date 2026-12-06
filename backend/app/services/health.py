from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def check_db(session: AsyncSession) -> bool:
    """Run a trivial query to prove the database is reachable."""
    result = await session.execute(text("SELECT 1"))
    return result.scalar_one() == 1
