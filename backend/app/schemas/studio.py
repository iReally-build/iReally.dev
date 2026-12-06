"""Request and response shapes for the Studio (/me/channel, /me/projects, /me/videos).

Everything a creator types is checked here, before any service runs.
"""

from datetime import datetime
from typing import Annotated

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
)

from app.schemas.common import OrmModel
from app.schemas.video import ProjectSummary

# Words that are (or may become) the first part of a page address.
RESERVED_SLUGS = {"api", "admin", "studio", "subscriptions", "watch", "c", "me"}
SLUG_CHARACTERS = set("abcdefghijklmnopqrstuvwxyz0123456789-")


def check_slug(value: str) -> str:
    if not 3 <= len(value) <= 40:
        raise ValueError("must be 3 to 40 characters long")
    if not set(value) <= SLUG_CHARACTERS:
        raise ValueError("may only contain lowercase letters, digits and hyphens")
    if value.startswith("-") or value.endswith("-"):
        raise ValueError("cannot start or end with a hyphen")
    if value in RESERVED_SLUGS:
        raise ValueError(f"'{value}' is reserved, please choose another")
    return value


def check_http_url(value: str | None) -> str | None:
    # Only real web links. These are shown as links to other people, and a
    # "javascript:" address would run code in their browser when clicked.
    if value is not None and not value.lower().startswith(("http://", "https://")):
        raise ValueError("must start with http:// or https://")
    return value


Slug = Annotated[str, AfterValidator(check_slug)]
Name = Annotated[str, StringConstraints(min_length=1, max_length=80)]
LongText = Annotated[str, StringConstraints(max_length=2000)]
Url = Annotated[str, StringConstraints(max_length=500), AfterValidator(check_http_url)]
Episode = Annotated[int, Field(ge=1, le=9999)]
# Where a video's highlight starts. 0 is refused because it is simply the
# beginning; 43200 seconds is 12 hours, the longest video YouTube accepts.
MAX_HIGHLIGHT_SECONDS = 43200
HighlightSeconds = Annotated[int, Field(ge=1, le=MAX_HIGHLIGHT_SECONDS)]


class StudioInput(BaseModel):
    # strip: " My channel " is stored as "My channel".
    # forbid: an unknown field (say "slug" in an update) is an error, rather
    # than being ignored and leaving the creator thinking it was saved.
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class UpdateInput(StudioInput):
    """Base for PATCH bodies: every field is optional, and only the fields
    that were sent are changed (see `changes`)."""

    def changes(self) -> dict:
        return self.model_dump(exclude_unset=True)


def not_null(value):
    if value is None:
        raise ValueError("cannot be empty")
    return value


# --- channel -----------------------------------------------------------------


class ChannelCreate(StudioInput):
    slug: Slug
    name: Name
    bio: LongText | None = None
    avatar_url: Url | None = None


class ChannelUpdate(UpdateInput):
    name: Name | None = None
    bio: LongText | None = None
    avatar_url: Url | None = None

    _name_not_null = field_validator("name")(not_null)


class MyChannelOut(OrmModel):
    slug: str
    name: str
    bio: str | None
    avatar_url: str | None
    subscriber_count: int
    # Only the owner sees this; public routes simply hide unapproved channels.
    is_approved: bool
    created_at: datetime


# --- projects ----------------------------------------------------------------


class ProjectCreate(StudioInput):
    slug: Slug
    name: Name
    description: LongText | None = None
    url: Url | None = None
    repo_url: Url | None = None


class ProjectUpdate(UpdateInput):
    name: Name | None = None
    description: LongText | None = None
    url: Url | None = None
    repo_url: Url | None = None

    _name_not_null = field_validator("name")(not_null)


class MyProjectOut(OrmModel):
    slug: str
    name: str
    description: str | None
    url: str | None
    repo_url: str | None
    created_at: datetime


# --- videos ------------------------------------------------------------------


class VideoCreate(StudioInput):
    url: Annotated[str, StringConstraints(min_length=1, max_length=500)]
    project_slug: str | None = None
    episode_number: Episode | None = None
    description: LongText | None = None
    highlight_start_seconds: HighlightSeconds | None = None


class VideoUpdate(UpdateInput):
    title: Annotated[str, StringConstraints(min_length=1, max_length=200)] | None = None
    description: LongText | None = None
    project_slug: str | None = None
    episode_number: Episode | None = None
    # Sending null clears the highlight, like episode_number.
    highlight_start_seconds: HighlightSeconds | None = None

    _title_not_null = field_validator("title")(not_null)


class MyVideoOut(OrmModel):
    id: int
    youtube_id: str
    title: str
    description: str | None
    thumbnail_url: str | None
    episode_number: int | None
    highlight_start_seconds: int | None
    view_count: int
    like_count: int
    published_at: datetime
    project: ProjectSummary | None
