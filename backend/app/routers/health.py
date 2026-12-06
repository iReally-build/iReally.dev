from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.schemas.health import Health
from app.services.health import check_db

router = APIRouter()


@router.get("/health")
async def health(session: AsyncSession = Depends(get_session)) -> Health:
    return Health(status="ok", db=await check_db(session))
