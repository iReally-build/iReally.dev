from pydantic import BaseModel, Field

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


# --- The phone app's sign-in ---------------------------------------------------


class LoginCodeIn(BaseModel):
    code: str = Field(min_length=1, max_length=200)


class RefreshIn(BaseModel):
    refresh_token: str = Field(min_length=1, max_length=2000)


class MobileTokens(AccessToken):
    """The app keeps the refresh token in the phone's keychain."""

    refresh_token: str
