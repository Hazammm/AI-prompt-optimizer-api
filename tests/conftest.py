import os
from collections.abc import AsyncIterator, Awaitable, Callable
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from apps.main import app
from core.config import get_settings
from database.session import get_session
from models import User
from routes.dependencies import get_optimizer
from tests.fakes import FakeOptimizer

os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/prompt_optimizer_test"
)
os.environ["JWT_SECRET_KEY"] = "test-secret-key-with-at-least-32-characters"
os.environ["DAILY_OPTIMIZATION_LIMIT"] = "3"

PASSWORD = "correct-horse-battery"

Headers = dict[str, str]
LoginAs = Callable[[str], Awaitable[Headers]]


@pytest.fixture(scope="session")
def migrated_database() -> None:
    command.upgrade(Config(Path(__file__).parent.parent / "alembic.ini"), "head")


@pytest.fixture
async def session_factory(
    migrated_database: None,
) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_async_engine(get_settings().database_url, poolclass=NullPool)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    yield factory
    async with factory() as session:
        await session.execute(delete(User))
        await session.commit()
    await engine.dispose()


@pytest.fixture
def optimizer() -> FakeOptimizer:
    return FakeOptimizer()


@pytest.fixture
async def client(
    session_factory: async_sessionmaker[AsyncSession], optimizer: FakeOptimizer
) -> AsyncIterator[AsyncClient]:
    async def get_test_session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_session] = get_test_session
    app.dependency_overrides[get_optimizer] = lambda: optimizer
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture
def login_as(client: AsyncClient) -> LoginAs:
    async def login(email: str) -> Headers:
        await client.post("/api/v1/auth/register", json={"email": email, "password": PASSWORD})
        response = await client.post(
            "/api/v1/auth/login", data={"username": email, "password": PASSWORD}
        )
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    return login
