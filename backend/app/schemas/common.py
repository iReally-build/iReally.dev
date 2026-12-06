from pydantic import BaseModel, ConfigDict


class OrmModel(BaseModel):
    """Base for responses built straight from SQLAlchemy objects."""

    model_config = ConfigDict(from_attributes=True)


class Page[T](BaseModel):
    """One page of a list. Pass next_cursor back as ?cursor= for the next page;
    null means this was the last page."""

    items: list[T]
    next_cursor: str | None
