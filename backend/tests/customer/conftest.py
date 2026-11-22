"""Pytest fixtures for Phase 6 customer code claiming & wallet tests."""

from datetime import date, timedelta
from typing import AsyncGenerator
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.core.rate_limit import reset_rate_limit_state
from app.core.security import create_access_token
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.batch import Batch, BatchStatus
from app.models.product import Product
from app.models.user import User, UserRole
from app.schemas.auth import RegisterRequest
import app.services.code_service as _code_svc
from app.services.auth_service import create_admin_user, register_customer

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
    reset_rate_limit_state()
    _code_svc._pending_exports.clear()
    yield
    reset_rate_limit_state()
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
        email="admin_customer_tests@factory.com",
        password="AdminP@ss1word!",
        full_name="Customer Suite Admin",
    )
    await db_session.commit()
    token = create_access_token(subject=str(admin.id), role=UserRole.ADMIN.value)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def customer_user(db_session: AsyncSession) -> User:
    """Create customer #1 entity."""
    customer = await register_customer(
        db=db_session,
        payload=RegisterRequest(
            email="primary_customer@example.com",
            password="CustomerP@ss1!",
            full_name="Primary Customer",
        ),
    )
    await db_session.commit()
    return customer


@pytest.fixture
async def customer_headers(customer_user: User) -> dict[str, str]:
    """Return Bearer auth header for customer #1."""
    token = create_access_token(subject=str(customer_user.id), role=UserRole.CUSTOMER.value)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def second_customer_user(db_session: AsyncSession) -> User:
    """Create customer #2 entity."""
    customer = await register_customer(
        db=db_session,
        payload=RegisterRequest(
            email="secondary_customer@example.com",
            password="CustomerP@ss2!",
            full_name="Secondary Customer",
        ),
    )
    await db_session.commit()
    return customer


@pytest.fixture
async def second_customer_headers(second_customer_user: User) -> dict[str, str]:
    """Return Bearer auth header for customer #2."""
    token = create_access_token(subject=str(second_customer_user.id), role=UserRole.CUSTOMER.value)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def active_product(db_session: AsyncSession) -> Product:
    """Create an active product with 100 points default."""
    product = Product(
        name="Precision Cordless Drill 18V",
        sku="DRILL-18V-PREC",
        description="High-precision industrial brushless drill",
        category="Power Tools",
        default_points=100,
        packaging_type="Molded Case",
        is_active=True,
    )
    db_session.add(product)
    await db_session.commit()
    await db_session.refresh(product)
    return product


@pytest.fixture
async def active_batch(db_session: AsyncSession, active_product: Product) -> Batch:
    """Create an active production batch."""
    batch = Batch(
        product_id=active_product.id,
        batch_number="BATCH-DRILL-2026-001",
        quantity=1000,
        generated_count=0,
        claimed_count=0,
        status=BatchStatus.ACTIVE,
        manufacturing_date=date.today() - timedelta(days=5),
        expiry_date=date.today() + timedelta(days=365),
    )
    db_session.add(batch)
    await db_session.commit()
    await db_session.refresh(batch)
    return batch
