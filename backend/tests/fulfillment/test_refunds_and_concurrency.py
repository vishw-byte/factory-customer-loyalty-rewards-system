"""
Integration and Security tests for Atomic Point Refunds, Restocking, and Ledger Integrity.
"""

import asyncio
import uuid
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestException, ConflictException
from app.models.batch import Batch, BatchStatus
from app.models.product import Product
from app.models.redemption import Redemption, RedemptionStatus
from app.models.reward import Reward
from app.models.user import User
from app.models.wallet import (
    ReferenceType,
    TransactionType,
    Wallet,
    WalletTransaction,
)
from app.services.claim_service import claim_code
from app.services.fulfillment_service import _execute_redemption_refund
from app.services.wallet_service import reconcile_wallet_ledger
from tests.fulfillment.conftest import fund_wallet


@pytest.mark.asyncio
async def test_admin_reject_triggers_atomic_refund_and_restock(
    client: AsyncClient,
    admin_headers: dict[str, str],
    customer_headers: dict[str, str],
    customer_user: User,
    physical_reward: Reward,
    db_session: AsyncSession,
):
    """
    Admin rejection of PENDING order:
    1. Status updated to REJECTED with cancelled_at timestamp.
    2. Exact points refunded to wallet (balance restored, lifetime_redeemed decremented).
    3. Reward stock quantity incremented by 1 (restocked); redeemed_count decremented.
    4. Exactly one immutable WalletTransaction with positive REFUND amount created.
    5. Reconcile ledger confirms 100% mathematical parity.
    """
    initial_balance = 1000
    await fund_wallet(db_session, customer_user.id, amount=initial_balance)
    points_cost = physical_reward.points_required
    initial_stock = physical_reward.stock_quantity

    # 1. Customer places order
    order_resp = await client.post(
        f"/api/v1/customer/rewards/{physical_reward.id}/redeem",
        json={"shipping_address": "456 Manufacturing Blvd, Unit 7, Detroit, MI 48201"},
        headers=customer_headers,
    )
    assert order_resp.status_code == 200
    order_id = uuid.UUID(order_resp.json()["redemption_id"])

    # Verify state after order
    wallet = (await db_session.execute(select(Wallet).where(Wallet.customer_id == customer_user.id))).scalar_one()
    assert wallet.balance == initial_balance - points_cost
    assert wallet.lifetime_redeemed == points_cost

    reward = (await db_session.execute(select(Reward).where(Reward.id == physical_reward.id))).scalar_one()
    assert reward.stock_quantity == initial_stock - 1
    assert reward.redeemed_count == 1

    # 2. Admin rejects order
    reject_resp = await client.patch(
        f"/api/v1/admin/redemptions/{order_id}/status",
        json={"status": "REJECTED", "notes": "Warehouse out of physical inventory"},
        headers=admin_headers,
    )
    assert reject_resp.status_code == 200
    reject_data = reject_resp.json()
    assert reject_data["status"] == "REJECTED"
    assert reject_data["cancelled_at"] is not None

    # 3. Verify Wallet Balance restored
    await db_session.refresh(wallet)
    assert wallet.balance == initial_balance
    assert wallet.lifetime_redeemed == 0

    # 4. Verify Reward Stock restocked
    await db_session.refresh(reward)
    assert reward.stock_quantity == initial_stock
    assert reward.redeemed_count == 0

    # 5. Verify Immutable REFUND WalletTransaction
    refund_tx_stmt = select(WalletTransaction).where(
        WalletTransaction.reference_type == ReferenceType.REDEMPTION,
        WalletTransaction.reference_id == order_id,
        WalletTransaction.transaction_type == TransactionType.REFUND,
    )
    refund_tx = (await db_session.execute(refund_tx_stmt)).scalar_one_or_none()
    assert refund_tx is not None
    assert refund_tx.amount == points_cost
    assert refund_tx.amount > 0  # Strictly positive for refunds
    assert refund_tx.balance_after == initial_balance
    assert "Warehouse out of physical inventory" in refund_tx.notes

    # 6. Cryptographic / Mathematical Reconciliation
    is_reconciled, balance, ledger_sum = await reconcile_wallet_ledger(db_session, customer_user.id)
    assert is_reconciled is True
    assert balance == initial_balance
    assert ledger_sum == initial_balance


@pytest.mark.asyncio
async def test_customer_cancel_triggers_atomic_refund_and_restock(
    client: AsyncClient,
    customer_headers: dict[str, str],
    customer_user: User,
    physical_reward: Reward,
    db_session: AsyncSession,
):
    """
    Customer self-cancellation of PENDING order:
    1. Returns 200 OK with new_balance and CANCELLED status.
    2. Status updated to CANCELLED.
    3. Points restored to wallet; reward inventory restocked.
    4. Positive REFUND ledger transaction recorded.
    5. Reconcile ledger confirms mathematical parity.
    """
    initial_balance = 1000
    await fund_wallet(db_session, customer_user.id, amount=initial_balance)
    points_cost = physical_reward.points_required
    initial_stock = physical_reward.stock_quantity

    # 1. Customer places order
    order_resp = await client.post(
        f"/api/v1/customer/rewards/{physical_reward.id}/redeem",
        json={"shipping_address": "888 Factory Road, Sector 4, Detroit, MI 48201"},
        headers=customer_headers,
    )
    order_id = order_resp.json()["redemption_id"]

    # 2. Customer cancels order
    cancel_resp = await client.post(
        f"/api/v1/customer/redemptions/{order_id}/cancel",
        headers=customer_headers,
    )
    assert cancel_resp.status_code == 200
    cancel_data = cancel_resp.json()
    assert cancel_data["success"] is True
    assert cancel_data["status"] == "CANCELLED"
    assert cancel_data["refunded_points"] == points_cost
    assert cancel_data["new_balance"] == initial_balance

    # 3. Verify database entities
    redemption = (await db_session.execute(select(Redemption).where(Redemption.id == uuid.UUID(order_id)))).scalar_one()
    assert redemption.status == RedemptionStatus.CANCELLED
    assert redemption.cancelled_at is not None

    wallet = (await db_session.execute(select(Wallet).where(Wallet.customer_id == customer_user.id))).scalar_one()
    assert wallet.balance == initial_balance

    reward = (await db_session.execute(select(Reward).where(Reward.id == physical_reward.id))).scalar_one()
    assert reward.stock_quantity == initial_stock
    assert reward.redeemed_count == 0

    # 4. Verify Positive REFUND transaction
    refund_tx_stmt = select(WalletTransaction).where(
        WalletTransaction.reference_type == ReferenceType.REDEMPTION,
        WalletTransaction.reference_id == uuid.UUID(order_id),
        WalletTransaction.transaction_type == TransactionType.REFUND,
    )
    refund_tx = (await db_session.execute(refund_tx_stmt)).scalar_one_or_none()
    assert refund_tx is not None
    assert refund_tx.amount == points_cost
    assert refund_tx.amount > 0
    assert refund_tx.balance_after == initial_balance

    # 5. Ledger Parity Check
    is_reconciled, balance, ledger_sum = await reconcile_wallet_ledger(db_session, customer_user.id)
    assert is_reconciled is True
    assert balance == initial_balance
    assert ledger_sum == initial_balance


@pytest.mark.asyncio
async def test_cancellation_rejected_after_shipped(
    client: AsyncClient,
    admin_headers: dict[str, str],
    customer_headers: dict[str, str],
    customer_user: User,
    physical_reward: Reward,
    db_session: AsyncSession,
):
    """Orders that are already SHIPPED cannot be cancelled by customer."""
    await fund_wallet(db_session, customer_user.id, amount=1000)

    # 1. Place order
    order_resp = await client.post(
        f"/api/v1/customer/rewards/{physical_reward.id}/redeem",
        json={"shipping_address": "777 Shipment Expressway, Detroit, MI 48201"},
        headers=customer_headers,
    )
    order_id = order_resp.json()["redemption_id"]

    # 2. Admin ships order
    await client.patch(
        f"/api/v1/admin/redemptions/{order_id}/status",
        json={"status": "SHIPPED"},
        headers=admin_headers,
    )

    # 3. Customer attempts to cancel shipped order -> 400 Bad Request
    cancel_resp = await client.post(
        f"/api/v1/customer/redemptions/{order_id}/cancel",
        headers=customer_headers,
    )
    assert cancel_resp.status_code == 400
    assert "only pending orders can be cancelled" in cancel_resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_duplicate_refund_prevention(
    client: AsyncClient,
    customer_headers: dict[str, str],
    customer_user: User,
    physical_reward: Reward,
    db_session: AsyncSession,
):
    """
    Guarantees no redemption can be refunded more than once.
    Second attempt via API receives 400.
    Direct engine call with existing REFUND transaction raises ConflictException.
    """
    await fund_wallet(db_session, customer_user.id, amount=1000)

    order_resp = await client.post(
        f"/api/v1/customer/rewards/{physical_reward.id}/redeem",
        json={"shipping_address": "999 Anti Double Refund Blvd, Detroit, MI 48201"},
        headers=customer_headers,
    )
    order_id = order_resp.json()["redemption_id"]

    # First cancel succeeds
    resp1 = await client.post(f"/api/v1/customer/redemptions/{order_id}/cancel", headers=customer_headers)
    assert resp1.status_code == 200

    # Second cancel via API fails
    resp2 = await client.post(f"/api/v1/customer/redemptions/{order_id}/cancel", headers=customer_headers)
    assert resp2.status_code == 400

    # Direct engine call raises ConflictException
    redemption = (await db_session.execute(select(Redemption).where(Redemption.id == uuid.UUID(order_id)))).scalar_one()
    with pytest.raises(ConflictException, match="already been refunded"):
        await _execute_redemption_refund(
            db=db_session,
            redemption=redemption,
            new_status=RedemptionStatus.CANCELLED,
            actor_user_id=customer_user.id,
        )


@pytest.mark.asyncio
async def test_zero_point_credit_prevention(db_session: AsyncSession, customer_user: User):
    """
    Phase 6 zero-point credit fix verification (TC-CLAIM-ZERO):
    - WalletTransaction constraint check_transaction_amount_nonzero prevents amount == 0.
    """
    wallet = (await fund_wallet(db_session, customer_user.id, amount=100))

    # Inserting amount == 0 violates database check constraint
    zero_txn = WalletTransaction(
        id=uuid.uuid4(),
        wallet_id=wallet.id,
        amount=0,
        transaction_type=TransactionType.CREDIT,
        reference_type=ReferenceType.PRODUCT_CODE,
        reference_id=uuid.uuid4(),
        balance_after=wallet.balance,
        notes="Zero point credit test",
    )
    db_session.add(zero_txn)
    with pytest.raises(IntegrityError):
        await db_session.commit()
    await db_session.rollback()


@pytest.mark.asyncio
async def test_refund_accounting_invariant_lifetime_redeemed_deficit(
    client: AsyncClient,
    customer_headers: dict[str, str],
    customer_user: User,
    physical_reward: Reward,
    db_session: AsyncSession,
):
    """
    Financial Invariant Check:
    If wallet.lifetime_redeemed is corrupt (< points_to_refund),
    _execute_redemption_refund aborts with BadRequestException and rolls back.
    No silent clamping occurs. Balance, stock, and status remain unchanged.
    """
    customer_id = customer_user.id
    reward_id = physical_reward.id
    await fund_wallet(db_session, customer_id, amount=1000)
    order_resp = await client.post(
        f"/api/v1/customer/rewards/{reward_id}/redeem",
        json={"shipping_address": "123 Invariant Deficit Street, Detroit, MI 48201"},
        headers=customer_headers,
    )
    order_id = uuid.UUID(order_resp.json()["redemption_id"])

    # Simulate anomalous corrupted state: lifetime_redeemed manually wiped to 0
    wallet = (await db_session.execute(select(Wallet).where(Wallet.customer_id == customer_id))).scalar_one()
    pre_balance = wallet.balance
    wallet.lifetime_redeemed = 0
    await db_session.commit()

    reward = (await db_session.execute(select(Reward).where(Reward.id == reward_id))).scalar_one()
    initial_stock = reward.stock_quantity

    redemption = (await db_session.execute(select(Redemption).where(Redemption.id == order_id))).scalar_one()

    # Invariant failure must reject without silent clamping
    with pytest.raises(BadRequestException, match="Financial accounting violation"):
        await _execute_redemption_refund(
            db=db_session,
            redemption=redemption,
            new_status=RedemptionStatus.CANCELLED,
            actor_user_id=customer_id,
        )
    await db_session.rollback()

    # Verify no partial refund or mutation occurred
    wallet = (await db_session.execute(select(Wallet).where(Wallet.customer_id == customer_id))).scalar_one()
    assert wallet.balance == pre_balance
    redemption = (await db_session.execute(select(Redemption).where(Redemption.id == order_id))).scalar_one()
    assert redemption.status == RedemptionStatus.PENDING

    reward = (await db_session.execute(select(Reward).where(Reward.id == reward_id))).scalar_one()
    assert reward.stock_quantity == initial_stock


@pytest.mark.asyncio
async def test_refund_accounting_invariant_reward_redeemed_count_zero(
    client: AsyncClient,
    customer_headers: dict[str, str],
    customer_user: User,
    physical_reward: Reward,
    db_session: AsyncSession,
):
    """
    Inventory Invariant Check:
    If reward.redeemed_count is corrupt (< 1),
    _execute_redemption_refund aborts with BadRequestException and rolls back.
    No silent clamping occurs.
    """
    customer_id = customer_user.id
    reward_id = physical_reward.id
    await fund_wallet(db_session, customer_id, amount=1000)
    order_resp = await client.post(
        f"/api/v1/customer/rewards/{reward_id}/redeem",
        json={"shipping_address": "456 Inventory Invariant Way, Detroit, MI 48201"},
        headers=customer_headers,
    )
    order_id = uuid.UUID(order_resp.json()["redemption_id"])

    # Corrupt inventory count: set redeemed_count = 0
    reward = (await db_session.execute(select(Reward).where(Reward.id == reward_id))).scalar_one()
    reward.redeemed_count = 0
    await db_session.commit()

    redemption = (await db_session.execute(select(Redemption).where(Redemption.id == order_id))).scalar_one()

    with pytest.raises(BadRequestException, match="Inventory accounting violation"):
        await _execute_redemption_refund(
            db=db_session,
            redemption=redemption,
            new_status=RedemptionStatus.CANCELLED,
            actor_user_id=customer_id,
        )
    await db_session.rollback()

    redemption = (await db_session.execute(select(Redemption).where(Redemption.id == order_id))).scalar_one()
    assert redemption.status == RedemptionStatus.PENDING


@pytest.mark.asyncio
async def test_partial_unique_index_duplicate_refund_enforcement(
    db_session: AsyncSession,
    customer_user: User,
):
    """
    Database Invariant Check (Task 2 & 3):
    Partial unique index uq_single_refund_per_redemption prevents multiple REFUND
    transactions for the same redemption reference_id at the database level.
    """
    wallet = await fund_wallet(db_session, customer_user.id, amount=500)
    ref_order_id = uuid.uuid4()

    # 1. First REFUND row succeeds
    refund1 = WalletTransaction(
        id=uuid.uuid4(),
        wallet_id=wallet.id,
        amount=150,
        transaction_type=TransactionType.REFUND,
        reference_type=ReferenceType.REDEMPTION,
        reference_id=ref_order_id,
        balance_after=wallet.balance + 150,
        notes="First valid refund",
    )
    db_session.add(refund1)
    await db_session.commit()

    # 2. Second REFUND for the SAME redemption reference_id violates partial unique index
    refund2 = WalletTransaction(
        id=uuid.uuid4(),
        wallet_id=wallet.id,
        amount=150,
        transaction_type=TransactionType.REFUND,
        reference_type=ReferenceType.REDEMPTION,
        reference_id=ref_order_id,
        balance_after=wallet.balance + 300,
        notes="Illegitimate duplicate refund",
    )
    db_session.add(refund2)
    with pytest.raises(IntegrityError):
        await db_session.commit()
    await db_session.rollback()


@pytest.mark.asyncio
async def test_check_constraints_product_and_batch_points(
    db_session: AsyncSession,
):
    """
    Database Constraints Check:
    - check_product_points_positive: Product.default_points > 0
    - check_batch_points_override_positive: Batch.points_override > 0
    """
    # 1. default_points = 0 violates check_product_points_positive
    bad_prod = Product(
        id=uuid.uuid4(),
        sku="TEST-ZERO-POINTS-SKU",
        name="Zero Points Tool",
        category="Tools",
        packaging_type="BOX",
        default_points=0,
    )
    db_session.add(bad_prod)
    with pytest.raises(IntegrityError):
        await db_session.flush()
    await db_session.rollback()

    # 2. points_override = 0 violates check_batch_points_override_positive
    valid_prod = Product(
        id=uuid.uuid4(),
        sku="TEST-VALID-SKU",
        name="Valid Product",
        category="Tools",
        packaging_type="BOX",
        default_points=100,
    )
    db_session.add(valid_prod)
    await db_session.flush()

    bad_batch = Batch(
        id=uuid.uuid4(),
        batch_number="BATCH-ZERO-OVERRIDE",
        product=valid_prod,
        quantity=50,
        points_override=0,
        status=BatchStatus.DRAFT,
    )
    db_session.add(bad_batch)
    with pytest.raises(IntegrityError):
        await db_session.flush()
    await db_session.rollback()
    db_session.add(valid_prod)
    await db_session.commit()

    bad_batch = Batch(
        id=uuid.uuid4(),
        batch_number="BATCH-ZERO-OVERRIDE",
        product_id=valid_prod.id,
        quantity=50,
        points_override=0,
        status=BatchStatus.DRAFT,
    )
    db_session.add(bad_batch)
    with pytest.raises(IntegrityError):
        await db_session.commit()
    await db_session.rollback()


@pytest.mark.asyncio
async def test_concurrent_cancellation_race_handling(
    client: AsyncClient,
    customer_headers: dict[str, str],
    customer_user: User,
    physical_reward: Reward,
    db_session: AsyncSession,
):
    """
    Concurrency Race Check:
    Two simultaneous cancellation requests dispatched via asyncio.gather.
    Exactly one request succeeds (HTTP 200); the racing request fails (HTTP 400).
    Net wallet balance is credited only once.
    Reconciliation verifies 100% ledger parity.
    """
    initial_balance = 1000
    await fund_wallet(db_session, customer_user.id, amount=initial_balance)
    order_resp = await client.post(
        f"/api/v1/customer/rewards/{physical_reward.id}/redeem",
        json={"shipping_address": "777 Concurrency Race Expressway, Detroit, MI 48201"},
        headers=customer_headers,
    )
    order_id = order_resp.json()["redemption_id"]

    # Dispatch simultaneous cancellation attempts
    cancel_url = f"/api/v1/customer/redemptions/{order_id}/cancel"
    res1, res2 = await asyncio.gather(
        client.post(cancel_url, headers=customer_headers),
        client.post(cancel_url, headers=customer_headers),
    )

    statuses = [res1.status_code, res2.status_code]
    assert 200 in statuses
    assert 400 in statuses or 409 in statuses

    # Verify points credited exactly once (restored to initial 1000)
    wallet = (await db_session.execute(select(Wallet).where(Wallet.customer_id == customer_user.id))).scalar_one()
    assert wallet.balance == initial_balance

    # Verify ledger parity
    is_reconciled, balance, ledger_sum = await reconcile_wallet_ledger(db_session, customer_user.id)
    assert is_reconciled is True
    assert balance == initial_balance
    assert ledger_sum == initial_balance
