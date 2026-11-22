"""Pytest fixtures for Phase 7 Rewards Catalog & Redemptions tests."""

from datetime import datetime, timezone
from typing import AsyncGenerator
import uuid
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.core.rate_limit import reset_rate_limit_state
from app.core.security import create_access_token
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.reward import Reward, RewardStatus, RewardType
from app.models.user import User, UserRole
from app.models.wallet import (
    ReferenceType,
    TransactionType,
    Wallet,
    WalletTransaction,
)
from app.schemas.auth import RegisterRequest
from app.services.auth_service import create_admin_user, register_customer
from app.services.wallet_service import get_or_create_wallet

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
    """Clear rate limits between tests."""
    reset_rate_limit_state()
    yield
    reset_rate_limit_state()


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
        email="rewards_admin@factory.com",
        password="AdminP@ss1word!",
        full_name="Rewards Admin",
    )
    await db_session.commit()
    token = create_access_token(subject=str(admin.id), role=UserRole.ADMIN.value)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def customer_user(db_session: AsyncSession) -> User:
    """Create primary customer entity."""
    customer = await register_customer(
        db=db_session,
        payload=RegisterRequest(
            email="rewards_customer@example.com",
            password="CustomerP@ss1!",
            full_name="Loyal Customer",
        ),
    )
    await db_session.commit()
    return customer


@pytest.fixture
async def customer_headers(customer_user: User) -> dict[str, str]:
    """Return Bearer auth header for customer."""
    token = create_access_token(subject=str(customer_user.id), role=UserRole.CUSTOMER.value)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def second_customer_user(db_session: AsyncSession) -> User:
    """Create secondary customer entity."""
    customer = await register_customer(
        db=db_session,
        payload=RegisterRequest(
            email="second_rewards_customer@example.com",
            password="CustomerP@ss2!",
            full_name="Second Loyal Customer",
        ),
    )
    await db_session.commit()
    return customer


@pytest.fixture
async def second_customer_headers(second_customer_user: User) -> dict[str, str]:
    """Return Bearer auth header for secondary customer."""
    token = create_access_token(subject=str(second_customer_user.id), role=UserRole.CUSTOMER.value)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def active_reward(db_session: AsyncSession) -> Reward:
    """Create an active catalog reward with stock."""
    now_utc = datetime.now(timezone.utc)
    reward = Reward(
        id=uuid.uuid4(),
        name="Industrial Steel Multi-Tool",
        description="Heavy-duty 14-in-1 multi-tool for workshop and field use.",
        category="Tools",
        points_required=150,
        stock_quantity=10,
        redeemed_count=0,
        reward_type=RewardType.DIGITAL_VOUCHER,
        image_url="https://images.factory.com/rewards/multi-tool.jpg",
        status=RewardStatus.ACTIVE,
        is_active=True,
        created_at=now_utc,
        updated_at=now_utc,
    )
    db_session.add(reward)
    await db_session.commit()
    return reward


@pytest.fixture
async def inactive_reward(db_session: AsyncSession) -> Reward:
    """Create an inactive catalog reward."""
    now_utc = datetime.now(timezone.utc)
    reward = Reward(
        id=uuid.uuid4(),
        name="Discontinued Factory Cap",
        description="Vintage embroidered baseball cap.",
        category="Merchandise",
        points_required=50,
        stock_quantity=5,
        redeemed_count=0,
        reward_type=RewardType.DIGITAL_VOUCHER,
        status=RewardStatus.INACTIVE,
        is_active=False,
        created_at=now_utc,
        updated_at=now_utc,
    )
    db_session.add(reward)
    await db_session.commit()
    return reward


async def fund_wallet(db: AsyncSession, customer_id: uuid.UUID, amount: int = 500) -> Wallet:
    """Helper to credit a customer's wallet and maintain mathematical ledger parity."""
    wallet = await get_or_create_wallet(db, customer_id)
    now_utc = datetime.now(timezone.utc)
    wallet.balance += amount
    wallet.lifetime_earned += amount
    wallet.updated_at = now_utc
    txn = WalletTransaction(
        id=uuid.uuid4(),
        wallet_id=wallet.id,
        amount=amount,
        transaction_type=TransactionType.CREDIT,
        reference_type=ReferenceType.PRODUCT_CODE,
        reference_id=uuid.uuid4(),
        balance_after=wallet.balance,
        notes="Test wallet funding",
        created_at=now_utc,
    )
    db.add(txn)
    await db.commit()
    return wallet
