from app.schemas.common import OrmModel


class MeOut(OrmModel):
    id: int
    username: str
    display_name: str | None
    avatar_url: str | None
    is_admin: bool
    # The slug of the channel this user owns, if any.
    channel_slug: str | None


class AccessToken(OrmModel):
    access_token: str
    token_type: str = "bearer"
