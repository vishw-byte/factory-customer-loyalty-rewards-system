"""Tests for database engine, session factory, and dependency configuration."""

from unittest.mock import AsyncMock, patch
import pytest
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.core.config import settings
import app.db.session
from app.db.session import (
    create_engine_and_session_factory,
    check_db_connectivity,
    dispose_engine,
    get_db,
)


@pytest.mark.asyncio
async def test_database_url_configured():
    """Verify that settings provide a valid database URL."""
    assert settings.DATABASE_URL is not None
    assert "postgresql" in settings.DATABASE_URL or "sqlite" in settings.DATABASE_URL


@pytest.mark.asyncio
async def test_create_engine_and_session_factory_sqlite():
    """Verify engine and session factory creation for SQLite URL."""
    url = "sqlite+aiosqlite:///:memory:"
    engine, session_factory = create_engine_and_session_factory(url)

    assert isinstance(engine, AsyncEngine)
    assert isinstance(session_factory, async_sessionmaker)

    # Test connecting to the engine
    async with session_factory() as session:
        assert isinstance(session, AsyncSession)

    await engine.dispose()


@pytest.mark.asyncio
async def test_create_engine_and_session_factory_postgres():
    """Verify engine and session factory creation for PostgreSQL URL."""
    url = "postgresql+asyncpg://user:pass@localhost:5432/testdb"
    engine, session_factory = create_engine_and_session_factory(url)

    assert isinstance(engine, AsyncEngine)
    assert isinstance(session_factory, async_sessionmaker)
    assert engine.pool.size() == 10

    await engine.dispose()


@pytest.mark.asyncio
async def test_get_db_lifecycle():
    """Verify get_db dependency yields session and handles lifecycle cleanly."""
    gen = get_db()
    session = await anext(gen)
    assert isinstance(session, AsyncSession)

    # Clean exit
    await gen.aclose()


@pytest.mark.asyncio
async def test_get_db_rollback_on_exception():
    """Verify get_db rolls back the session if an error is raised during processing."""
    mock_session = AsyncMock(spec=AsyncSession)

    class MockSessionContext:
        async def __aenter__(self):
            return mock_session

        async def __aexit__(self, exc_type, exc_val, exc_tb):
            return None

    with patch("app.db.session.async_session_factory", return_value=MockSessionContext()):
        gen = get_db()
        session = await anext(gen)
        assert session is mock_session
        with pytest.raises(RuntimeError, match="Simulated database error"):
            try:
                raise RuntimeError("Simulated database error")
            except Exception as e:
                await gen.athrow(e)

        mock_session.rollback.assert_awaited_once()
        mock_session.close.assert_awaited_once()


@pytest.mark.asyncio
async def test_check_db_connectivity_failure():
    """Verify check_db_connectivity returns False when connection fails."""
    mock_engine = AsyncMock(spec=AsyncEngine)
    mock_engine.connect.side_effect = Exception("Connection refused")
    with patch("app.db.session.engine", mock_engine):
        is_connected = await check_db_connectivity()
        assert is_connected is False


@pytest.mark.asyncio
async def test_dispose_engine():
    """Verify dispose_engine cleanly disposes connection pool."""
    mock_engine = AsyncMock(spec=AsyncEngine)
    with patch("app.db.session.engine", mock_engine):
        await dispose_engine()
        mock_engine.dispose.assert_awaited_once()
