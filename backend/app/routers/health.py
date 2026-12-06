from fastapi import APIRouter

from app.routers.params import Session
from app.schemas.health import Health
from app.services.health import check_db

router = APIRouter()


@router.get("/health")
async def health(session: Session) -> Health:
    return Health(status="ok", db=await check_db(session))
