"""PostgreSQL Concurrency & Race-Condition Test Suite.

This module validates that row-level locks (SELECT ... FOR UPDATE) and atomic database transactions
prevent race conditions, double-spending, inventory overselling, and lost updates under
high-concurrency execution.

REQUIREMENTS:
- Requires a live PostgreSQL database instance with asyncpg driver.
- Set environment variable TEST_POSTGRES_URL (e.g. postgresql+asyncpg://postgres:postgres@localhost:5432/rewards_test)
- In local SQLite environments, these tests are skipped with an explicit explanatory message because
  SQLite in-memory shared cache does not emulate PostgreSQL multi-connection row-level locks.
"""

import asyncio
from datetime import date, datetime, timedelta, timezone
import os
import uuid
import pytest
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.security import hash_password
from app.db.base import Base
from app.models.product import Product
from app.models.batch import Batch
from app.models.product_code import CodeStatus, ProductCode
from app.models.redemption import Redemption, RedemptionStatus
from app.models.reward import Reward, RewardStatus, RewardType
from app.models.user import User, UserRole, UserStatus
from app.models.wallet import ReferenceType, TransactionType, Wallet, WalletTransaction
from app.services import claim_service, fulfillment_service, redemption_service, wallet_service
from app.core.exceptions import BadRequestException, ConflictException

# Detect PostgreSQL test database URL
TEST_POSTGRES_URL = os.environ.get("TEST_POSTGRES_URL", "")

pytestmark = pytest.mark.skipif(
    not TEST_POSTGRES_URL.startswith("postgresql"),
    reason=(
        "PostgreSQL daemon is not available in local test environment. "
        "Concurrency tests requiring PostgreSQL row-level locks (SELECT ... FOR UPDATE) "
        "and multi-connection transactions require a running PostgreSQL instance configured via TEST_POSTGRES_URL. "
        "See DATABASE_OPERATIONS.md for staging/CI execution instructions."
    ),
)


@pytest.fixture(scope="module")
async def pg_engine():
    """Module-scoped PostgreSQL engine."""
    engine = create_async_engine(
        TEST_POSTGRES_URL,
        pool_size=10,
        max_overflow=20,
        echo=False,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.fixture
def pg_session_factory(pg_engine):
    """Session factory for creating concurrent sessions across parallel coroutines."""
    return async_sessionmaker(bind=pg_engine, class_=AsyncSession, expire_on_commit=False)


# ---------------------------------------------------------------------------
# Helpers for Seeding Database Entities
# ---------------------------------------------------------------------------

async def create_user_with_wallet(session: AsyncSession, email: str, role: UserRole = UserRole.CUSTOMER) -> User:
    """Create a user and their initial wallet."""
    user = User(
        id=uuid.uuid4(),
        email=email,
        password_hash=hash_password("TestPassword123!"),
        full_name=f"User {email}",
        role=role,
        status=UserStatus.ACTIVE,
    )
    session.add(user)
    await session.flush()

    wallet = Wallet(
        id=uuid.uuid4(),
        customer_id=user.id,
        balance=0,
        lifetime_earned=0,
        lifetime_redeemed=0,
    )
    session.add(wallet)
    await session.commit()
    return user


# ---------------------------------------------------------------------------
# CONCURRENCY TEST 1: Two customers claim the exact same code simultaneously
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_concurrent_claim_same_code(pg_session_factory):
    """
    Race Condition: 2 different customers attempt to claim the exact same code
    simultaneously in two independent database transactions.
    
    Expected:
    - Exactly one transaction succeeds (status becomes CLAIMED).
    - Exactly one transaction fails with ConflictException.
    - No double crediting of points.
    """
    async with pg_session_factory() as session:
        cust1 = await create_user_with_wallet(session, "cust1_claim@test.com")
        cust2 = await create_user_with_wallet(session, "cust2_claim@test.com")

        # Create product, batch, and 1 code
        product = Product(
            id=uuid.uuid4(),
            name="Concurrent Tool",
            sku=f"SKU-CONC-{uuid.uuid4().hex[:6]}",
            default_points=150,
        )
        session.add(product)
        await session.flush()

        batch = Batch(
            id=uuid.uuid4(),
            product_id=product.id,
            batch_number=f"BATCH-CONC-{uuid.uuid4().hex[:6]}",
            quantity=1,
            manufacturing_date=date.today(),
            expiry_date=date.today() + timedelta(days=180),
        )
        session.add(batch)
        await session.flush()

        raw_code = "CONC-TEST-CODE-0001"
        code_hash = claim_service.compute_code_hash(raw_code)
        product_code = ProductCode(
            id=uuid.uuid4(),
            batch_id=batch.id,
            serial_number=f"SN-{uuid.uuid4().hex[:8]}",
            code_hash=code_hash,
            status=CodeStatus.GENERATED,
        )
        session.add(product_code)
        await session.commit()

    async def attempt_claim(user_id: uuid.UUID):
        async with pg_session_factory() as s:
            try:
                res = await claim_service.claim_code(
                    db=s,
                    customer_id=user_id,
                    product_code_plain=raw_code,
                    ip_address="127.0.0.1",
                )
                await s.commit()
                return ("SUCCESS", res)
            except Exception as e:
                await s.rollback()
                return ("FAILED", e)

    results = await asyncio.gather(
        attempt_claim(cust1.id),
        attempt_claim(cust2.id),
    )

    statuses = [r[0] for r in results]
    assert statuses.count("SUCCESS") == 1, f"Expected exactly 1 success, got: {statuses}"
    assert statuses.count("FAILED") == 1, f"Expected exactly 1 failure, got: {statuses}"

    failed_exc = [r[1] for r in results if r[0] == "FAILED"][0]
    assert isinstance(failed_exc, ConflictException) or "claimed" in str(failed_exc).lower()


# ---------------------------------------------------------------------------
# CONCURRENCY TEST 2: Same customer claims 2 different codes concurrently
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_concurrent_claims_same_customer(pg_session_factory):
    """
    Race Condition: The same customer claims 2 distinct valid codes concurrently.
    
    Expected:
    - Both claims succeed without lost updates.
    - Customer wallet balance reflects sum of both codes.
    - Two separate credit transactions in the ledger.
    """
    async with pg_session_factory() as session:
        cust = await create_user_with_wallet(session, "cust_multi_claim@test.com")

        product = Product(
            id=uuid.uuid4(),
            name="Multi Tool",
            sku=f"SKU-MULTI-{uuid.uuid4().hex[:6]}",
            default_points=100,
        )
        session.add(product)
        await session.flush()

        batch = Batch(
            id=uuid.uuid4(),
            product_id=product.id,
            batch_number=f"BATCH-MULTI-{uuid.uuid4().hex[:6]}",
            quantity=2,
            manufacturing_date=date.today(),
            expiry_date=date.today() + timedelta(days=180),
        )
        session.add(batch)
        await session.flush()

        code1 = "MULTI-CODE-0001-A"
        code2 = "MULTI-CODE-0002-B"

        pc1 = ProductCode(
            id=uuid.uuid4(),
            batch_id=batch.id,
            serial_number=f"SN-A-{uuid.uuid4().hex[:6]}",
            code_hash=claim_service.compute_code_hash(code1),
            status=CodeStatus.GENERATED,
        )
        pc2 = ProductCode(
            id=uuid.uuid4(),
            batch_id=batch.id,
            serial_number=f"SN-B-{uuid.uuid4().hex[:6]}",
            code_hash=claim_service.compute_code_hash(code2),
            status=CodeStatus.GENERATED,
        )
        session.add_all([pc1, pc2])
        await session.commit()

    async def attempt_claim(code_plain: str):
        async with pg_session_factory() as s:
            res = await claim_service.claim_code(
                db=s,
                customer_id=cust.id,
                product_code_plain=code_plain,
                ip_address="127.0.0.1",
            )
            await s.commit()
            return res

    res1, res2 = await asyncio.gather(
        attempt_claim(code1),
        attempt_claim(code2),
    )

    # Verify final wallet balance in DB
    async with pg_session_factory() as session:
        wallet = (await session.execute(
            select(Wallet).where(Wallet.customer_id == cust.id)
        )).scalar_one()
        assert wallet.balance == 200
        assert wallet.lifetime_earned == 200

        txns = (await session.execute(
            select(WalletTransaction).where(WalletTransaction.wallet_id == wallet.id)
        )).scalars().all()
        assert len(txns) == 2


# ---------------------------------------------------------------------------
# CONCURRENCY TEST 3: Concurrent wallet updates (Atomic ledger & balance)
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_concurrent_wallet_updates(pg_session_factory):
    """
    Race Condition: 5 parallel workers crediting points to the same wallet.
    
    Expected:
    - Row-level lock (SELECT FOR UPDATE) serializes wallet updates.
    - No lost updates occur.
    - Final balance is exactly 5 * 50 = 250 points.
    """
    async with pg_session_factory() as session:
        cust = await create_user_with_wallet(session, "cust_wallet_conc@test.com")

    async def credit_points(amount: int):
        async with pg_session_factory() as s:
            await wallet_service.credit_wallet(
                db=s,
                customer_id=cust.id,
                amount=amount,
                reference_type=ReferenceType.ADMIN_ADJUSTMENT,
                reference_id=uuid.uuid4(),
                notes="Concurrent test credit",
            )
            await s.commit()

    await asyncio.gather(*(credit_points(50) for _ in range(5)))

    async with pg_session_factory() as session:
        wallet = (await session.execute(
            select(Wallet).where(Wallet.customer_id == cust.id)
        )).scalar_one()
        assert wallet.balance == 250
        assert wallet.lifetime_earned == 250


# ---------------------------------------------------------------------------
# CONCURRENCY TEST 4: Concurrent redemptions against limited reward stock
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_concurrent_redemptions_limited_stock(pg_session_factory):
    """
    Race Condition: Reward with stock_quantity = 1.
    Two customers simultaneously attempt to redeem the last unit.
    
    Expected:
    - Exactly 1 customer succeeds (PENDING redemption).
    - Exactly 1 customer fails with Out of Stock (stock cannot become negative).
    - Reward stock_quantity becomes 0 and redeemed_count becomes 1.
    - Failed customer retains all points.
    """
    async with pg_session_factory() as session:
        cust_a = await create_user_with_wallet(session, "cust_a_redeem@test.com")
        cust_b = await create_user_with_wallet(session, "cust_b_redeem@test.com")

        # Fund both wallets with 500 points
        await wallet_service.credit_wallet(
            db=session,
            customer_id=cust_a.id,
            amount=500,
            reference_type=ReferenceType.ADMIN_ADJUSTMENT,
            notes="Initial funding A",
        )
        await wallet_service.credit_wallet(
            db=session,
            customer_id=cust_b.id,
            amount=500,
            reference_type=ReferenceType.ADMIN_ADJUSTMENT,
            notes="Initial funding B",
        )

        reward = Reward(
            id=uuid.uuid4(),
            name="Limited Edition Socket Set",
            description="Only 1 left in factory inventory",
            points_required=300,
            stock_quantity=1,
            reward_type=RewardType.PHYSICAL_GOOD,
            status=RewardStatus.ACTIVE,
        )
        session.add(reward)
        await session.commit()
        reward_id = reward.id

    async def attempt_redeem(user_id: uuid.UUID):
        async with pg_session_factory() as s:
            try:
                res = await redemption_service.redeem_reward(
                    db=s,
                    customer_id=user_id,
                    reward_id=reward_id,
                    shipping_address="Factory Test Bay 5",
                    ip_address="127.0.0.1",
                )
                await s.commit()
                return ("SUCCESS", res)
            except Exception as e:
                await s.rollback()
                return ("FAILED", e)

    results = await asyncio.gather(
        attempt_redeem(cust_a.id),
        attempt_redeem(cust_b.id),
    )

    statuses = [r[0] for r in results]
    assert statuses.count("SUCCESS") == 1
    assert statuses.count("FAILED") == 1

    # Verify inventory in DB
    async with pg_session_factory() as session:
        r = (await session.execute(select(Reward).where(Reward.id == reward_id))).scalar_one()
        assert r.stock_quantity == 0
        assert r.redeemed_count == 1


# ---------------------------------------------------------------------------
# CONCURRENCY TEST 5: Duplicate refund attempts for the same redemption
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_concurrent_duplicate_refunds(pg_session_factory):
    """
    Race Condition: Two admins concurrently attempt to REJECT/refund the same redemption.
    
    Expected:
    - Exactly one transaction performs status transition and credits refund.
    - Exactly one transaction is rejected (due to terminal status or invalid transition).
    - Customer wallet is credited points exactly once.
    """
    async with pg_session_factory() as session:
        admin1 = await create_user_with_wallet(session, "admin1_conc@test.com", role=UserRole.ADMIN)
        admin2 = await create_user_with_wallet(session, "admin2_conc@test.com", role=UserRole.ADMIN)
        cust = await create_user_with_wallet(session, "cust_refund_conc@test.com")

        # Fund wallet and create redemption
        await wallet_service.credit_wallet(
            db=session,
            customer_id=cust.id,
            amount=400,
            reference_type=ReferenceType.ADMIN_ADJUSTMENT,
            notes="Funding for refund test",
        )

        reward = Reward(
            id=uuid.uuid4(),
            name="Refund Test Drill",
            points_required=200,
            stock_quantity=10,
            reward_type=RewardType.PHYSICAL_GOOD,
            status=RewardStatus.ACTIVE,
        )
        session.add(reward)
        await session.commit()

        redemption = await redemption_service.redeem_reward(
            db=session,
            customer_id=cust.id,
            reward_id=reward.id,
            shipping_address="Test Dock 1",
            ip_address="127.0.0.1",
        )
        await session.commit()
        redemption_id = redemption.id

    async def attempt_reject(admin_id: uuid.UUID):
        async with pg_session_factory() as s:
            try:
                res = await fulfillment_service.update_redemption_status(
                    db=s,
                    redemption_id=redemption_id,
                    new_status=RedemptionStatus.REJECTED,
                    actor_user_id=admin_id,
                    rejection_reason="Duplicate refund race test",
                    ip_address="127.0.0.1",
                )
                await s.commit()
                return ("SUCCESS", res)
            except Exception as e:
                await s.rollback()
                return ("FAILED", e)

    results = await asyncio.gather(
        attempt_reject(admin1.id),
        attempt_reject(admin2.id),
    )

    statuses = [r[0] for r in results]
    assert statuses.count("SUCCESS") == 1
    assert statuses.count("FAILED") == 1

    # Verify wallet has exactly 1 refund (balance restored to 400)
    async with pg_session_factory() as session:
        wallet = (await session.execute(
            select(Wallet).where(Wallet.customer_id == cust.id)
        )).scalar_one()
        assert wallet.balance == 400
        assert wallet.lifetime_redeemed == 0

        refund_txns = (await session.execute(
            select(WalletTransaction).where(
                WalletTransaction.wallet_id == wallet.id,
                WalletTransaction.transaction_type == TransactionType.REFUND,
            )
        )).scalars().all()
        assert len(refund_txns) == 1


# ---------------------------------------------------------------------------
# CONCURRENCY TEST 6: Concurrent refresh token rotation
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_concurrent_refresh_token_rotation(pg_session_factory):
    """
    Race Condition: Customer presents the same refresh token concurrently in 2 requests.
    
    Expected:
    - Token replay detection mechanisms ensure at most 1 token rotation succeeds.
    - If reuse is detected, family revocation prevents replay vulnerability.
    """
    from app.core.security import create_refresh_token_value, hash_token
    from app.models.refresh_token import RefreshToken
    from app.services import auth_service

    raw_token = create_refresh_token_value()
    async with pg_session_factory() as session:
        user = await create_user_with_wallet(session, "cust_token_rot@test.com")
        db_token = RefreshToken(
            id=uuid.uuid4(),
            user_id=user.id,
            token_hash=hash_token(raw_token),
            expires_at=datetime.now(timezone.utc) + timedelta(days=7),
            is_revoked=False,
        )
        session.add(db_token)
        await session.commit()

    async def rotate_token():
        async with pg_session_factory() as s:
            try:
                res = await auth_service.rotate_refresh_token(
                    db=s, raw_refresh_token=raw_token, ip="127.0.0.1"
                )
                await s.commit()
                return ("SUCCESS", res)
            except Exception as e:
                await s.rollback()
                return ("FAILED", e)

    results = await asyncio.gather(rotate_token(), rotate_token())
    statuses = [r[0] for r in results]
    # At most 1 rotation can succeed
    assert statuses.count("SUCCESS") <= 1
