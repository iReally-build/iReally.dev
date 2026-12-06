from fastapi import APIRouter

from app.routers.params import CurrentUser, Session
from app.schemas.user import MeOut
from app.services import users

router = APIRouter(tags=["me"])


@router.get("/me", response_model=MeOut)
async def get_me(session: Session, user: CurrentUser):
    return {
        "id": user.id,
        "username": user.username,
        "display_name": user.display_name,
        "avatar_url": user.avatar_url,
        "is_admin": user.is_admin,
        "channel_slug": await users.get_channel_slug(session, user.id),
    }
