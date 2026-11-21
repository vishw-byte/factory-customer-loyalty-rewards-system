"""Pytest fixtures for Phase 5 secure product code generation tests."""

from datetime import date, timedelta
from typing import AsyncGenerator
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.batch import Batch, BatchStatus
from app.models.product import Product
from app.models.user import UserRole
from app.services.auth_service import create_admin_user, register_customer
from app.schemas.auth import RegisterRequest
from app.core.security import create_access_token
import app.core.rate_limit as _rl_module
import app.services.code_service as _code_svc

TEST_DB_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(
    TEST_DB_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


@pytest.fixture(autouse=True)
def reset_state():
    """Clear in-process rate limits and ephemeral exports between tests."""
    _rl_module._buckets.clear()
    _code_svc._pending_exports.clear()
    yield
    _rl_module._buckets.clear()
    _code_svc._pending_exports.clear()


@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Isolate SQLite database per test."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with TestSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """AsyncClient wired with per-test DB dependency override."""
    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest.fixture
async def admin_headers(db_session: AsyncSession) -> dict[str, str]:
    """Create an admin user and return Bearer auth header."""
    admin = await create_admin_user(
        db=db_session,
        email="admin_p5@factory.com",
        password="AdminP@ss1word!",
        full_name="Phase5 Security Admin",
    )
    await db_session.commit()
    token = create_access_token(subject=str(admin.id), role=UserRole.ADMIN.value)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def customer_headers(db_session: AsyncSession) -> dict[str, str]:
    """Create a customer user and return Bearer auth header."""
    customer = await register_customer(
        db=db_session,
        payload=RegisterRequest(
            email="customer_p5@example.com",
            password="CustomerP@ss1!",
            full_name="Phase5 Customer",
        ),
    )
    await db_session.commit()
    token = create_access_token(subject=str(customer.id), role=UserRole.CUSTOMER.value)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def active_product(db_session: AsyncSession) -> Product:
    """Create an active product in DB."""
    product = Product(
        name="Industrial Reciprocating Saw 1200W",
        sku="SAW-1200W-01",
        description="Heavy-duty reciprocating saw",
        category="Power Tools",
        default_points=150,
        packaging_type="Rigid Case",
        is_active=True,
    )
    db_session.add(product)
    await db_session.commit()
    await db_session.refresh(product)
    return product


@pytest.fixture
async def inactive_product(db_session: AsyncSession) -> Product:
    """Create an inactive product in DB."""
    product = Product(
        name="Archived Demolition Hammer",
        sku="HAM-ARCH-99",
        category="Demolition",
        default_points=200,
        packaging_type="Box",
        is_active=False,
    )
    db_session.add(product)
    await db_session.commit()
    await db_session.refresh(product)
    return product


@pytest.fixture
async def active_batch(db_session: AsyncSession, active_product: Product) -> Batch:
    """Create an active production batch with capacity for 5,000 units."""
    batch = Batch(
        product_id=active_product.id,
        batch_number="BATCH-2026-SAW-001",
        quantity=5000,
        generated_count=0,
        claimed_count=0,
        status=BatchStatus.ACTIVE,
        manufacturing_date=date.today() - timedelta(days=2),
        expiry_date=date.today() + timedelta(days=730),
    )
    db_session.add(batch)
    await db_session.commit()
    await db_session.refresh(batch)
    return batch
