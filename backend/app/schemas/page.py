from app.schemas.common import OrmModel


class PageMetaOut(OrmModel):
    title: str
    description: str
    image: str
    # null for addresses that are not a public page.
    url: str | None
    type: str
    # false: search engines are asked not to list this address.
    index: bool
