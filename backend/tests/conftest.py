from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import engine, get_session
from app.main import app
from app.models import Base


@pytest.fixture
async def session() -> AsyncIterator[AsyncSession]:
    """A session whose work is rolled back, so tests never leave data behind.

    Everything runs inside one outer transaction. Postgres DDL is
    transactional too, so create_all is also undone (and is a no-op when
    `make migrate` has already created the tables).

    Tests share the development database, so existing rows are deleted
    first: feed tests need to know exactly which videos exist. The delete
    is part of the same transaction and is rolled back with everything else.
    """
    async with engine.connect() as connection:
        transaction = await connection.begin()
        await connection.run_sync(Base.metadata.create_all)
        for table in reversed(Base.metadata.sorted_tables):
            await connection.execute(table.delete())
        # create_savepoint: a commit inside the test only releases a
        # savepoint; the outer transaction stays open for the rollback.
        async with AsyncSession(
            bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False
        ) as db_session:
            yield db_session
        await transaction.rollback()


@pytest.fixture
async def client(session: AsyncSession) -> AsyncIterator[AsyncClient]:
    """An HTTP client whose requests use the rolled-back test session."""

    async def use_test_session() -> AsyncIterator[AsyncSession]:
        yield session

    app.dependency_overrides[get_session] = use_test_session
    # ASGITransport calls the app in-process: no server needed.
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http:
        yield http
    app.dependency_overrides.clear()
