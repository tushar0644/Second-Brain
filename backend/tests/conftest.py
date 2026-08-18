import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import get_settings
from app.db.session import get_db
from app.main import app
from app.models import User

settings = get_settings()

# Tests run under pytest-asyncio's function-scoped event loop, so a fresh
# connection is required per test rather than reusing a pooled one created
# under a different (already-closed) loop. NullPool disables pooling.
test_engine = create_async_engine(
    settings.database_url,
    poolclass=NullPool,
    connect_args={"ssl": True} if "asyncpg" in settings.database_url else {},
)
TestSessionLocal = async_sessionmaker(bind=test_engine, class_=AsyncSession, expire_on_commit=False)


async def _override_get_db():
    async with TestSessionLocal() as session:
        yield session


# The app's own module-level engine uses QueuePool, which reuses
# connections across requests — great in production, but it hands out
# connections tied to a different (already-closed) event loop once
# pytest-asyncio moves to the next test. Route every request the app
# handles in tests through the NullPool engine above instead.
app.dependency_overrides[get_db] = _override_get_db


@pytest.fixture
async def db_session() -> AsyncSession:
    """Yields a DB session, rolled back after the test so nothing written
    during the test is left behind in Neon."""
    async with TestSessionLocal() as session:
        try:
            yield session
        finally:
            await session.rollback()


def unique_email() -> str:
    return f"api-test-{uuid.uuid4().hex[:12]}@example.com"


@pytest.fixture
async def api_client():
    """An httpx client bound to the FastAPI app, plus a registry of emails
    created during the test so they (and their documents, via cascade) can
    be cleaned up from Neon afterwards."""
    created_emails: list[str] = []

    async def register() -> tuple[AsyncClient, str, dict]:
        email = unique_email()
        created_emails.append(email)
        response = await client.post(
            "/api/auth/register", json={"email": email, "password": "testpass123"}
        )
        token = response.json()["access_token"]
        return email, {"Authorization": f"Bearer {token}"}

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        client.register_user = register
        try:
            yield client
        finally:
            if created_emails:
                async with TestSessionLocal() as session:
                    await session.execute(delete(User).where(User.email.in_(created_emails)))
                    # Tags are shared/global; drop any left with no documents.
                    await session.execute(
                        text(
                            "DELETE FROM tags WHERE id NOT IN "
                            "(SELECT DISTINCT tag_id FROM document_tags)"
                        )
                    )
                    await session.commit()
