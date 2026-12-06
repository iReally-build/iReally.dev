from collections.abc import AsyncIterator

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import engine
from app.models import Base


@pytest.fixture
async def session() -> AsyncIterator[AsyncSession]:
    """A session whose work is rolled back, so tests never leave data behind.

    Everything runs inside one outer transaction. Postgres DDL is
    transactional too, so create_all is also undone (and is a no-op when
    `make migrate` has already created the tables).
    """
    async with engine.connect() as connection:
        transaction = await connection.begin()
        await connection.run_sync(Base.metadata.create_all)
        # create_savepoint: a commit inside the test only releases a
        # savepoint; the outer transaction stays open for the rollback.
        async with AsyncSession(
            bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False
        ) as db_session:
            yield db_session
        await transaction.rollback()
