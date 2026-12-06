from typing import Annotated

from fastapi import Depends, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session

# Shared parameter types, so every list route pages the same way.
Session = Annotated[AsyncSession, Depends(get_session)]
Cursor = Annotated[str | None, Query(description="next_cursor from the previous page")]
Limit = Annotated[int, Query(ge=1, le=50)]
# Ids are 32-bit integers in Postgres; anything outside that range cannot
# exist, so reject it here (422) instead of letting the query fail (500).
Id = Annotated[int, Path(ge=1, le=2**31 - 1)]
