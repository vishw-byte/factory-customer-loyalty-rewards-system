"""
Unit and Integration tests for Customer Reward Redemptions, Financial Ledger Invariants, and Concurrency.
"""

import uuid
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.redemption import Redemption, RedemptionStatus
from app.models.reward import Reward, RewardStatus, RewardType
from app.models.user import User
from app.models.wallet import (
    ReferenceType,
    TransactionType,
    Wallet,
    WalletTransaction,
)
from app.services.wallet_service import reconcile_wallet_ledger
from tests.rewards.conftest import fund_wallet

REDEEM_URL_TEMPLATE = "/api/v1/customer/rewards/{reward_id}/redeem"


@pytest.mark.asyncio
async def test_redemption_success_flow(
    client: AsyncClient,
    customer_headers: dict[str, str],
    customer_user: User,
    active_reward: Reward,
    db_session: AsyncSession,
):
    """
    Complete successful reward redemption:
    1. Wallet is debited by reward.points_required.
    2. Reward stock is decremented by 1; redeemed_count incremented by 1.
    3. Exactly one Redemption record is created.
    4. Exactly one WalletTransaction with negative amount is recorded in append-only ledger.
    5. balance_after matches wallet.balance.
    """
    initial_funding = 500
    await fund_wallet(db_session, customer_user.id, amount=initial_funding)

    initial_stock = active_reward.stock_quantity
    initial_redeemed = active_reward.redeemed_count
    points_required = active_reward.points_required

    url = REDEEM_URL_TEMPLATE.format(reward_id=active_reward.id)
    payload = {"shipping_address": "456 Manufacturing Way, Suite 10, Industrial Park"}
    resp = await client.post(url, json=payload, headers=customer_headers)

    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert data["reward_id"] == str(active_reward.id)
    assert data["reward_name"] == active_reward.name
    assert data["points_spent"] == points_required
    assert data["remaining_balance"] == initial_funding - points_required
    assert data["status"] == "COMPLETED"
    assert "redemption_id" in data
    assert "transaction_id" in data

    # 1. Verify database wallet balance
    wallet = (await db_session.execute(select(Wallet).where(Wallet.customer_id == customer_user.id))).scalar_one()
    assert wallet.balance == initial_funding - points_required
    assert wallet.lifetime_redeemed == points_required

    # 2. Verify database reward stock
    reward = (await db_session.execute(select(Reward).where(Reward.id == active_reward.id))).scalar_one()
    assert reward.stock_quantity == initial_stock - 1
    assert reward.redeemed_count == initial_redeemed + 1

    # 3. Verify Redemption record
    redemption_id = uuid.UUID(data["redemption_id"])
    redemption = (await db_session.execute(select(Redemption).where(Redemption.id == redemption_id))).scalar_one()
    assert redemption.customer_id == customer_user.id
    assert redemption.reward_id == active_reward.id
    assert redemption.points_spent == points_required
    assert redemption.status == RedemptionStatus.COMPLETED

    # 4. Verify WalletTransaction record (Strict negative debit)
    txn_id = uuid.UUID(data["transaction_id"])
    txn = (await db_session.execute(select(WalletTransaction).where(WalletTransaction.id == txn_id))).scalar_one()
    assert txn.wallet_id == wallet.id
    assert txn.amount == -points_required
    assert txn.amount < 0
    assert txn.transaction_type == TransactionType.DEBIT
    assert txn.reference_type == ReferenceType.REDEMPTION
    assert txn.reference_id == redemption.id
    assert txn.balance_after == wallet.balance


@pytest.mark.asyncio
async def test_redemption_insufficient_balance_rejected(
    client: AsyncClient,
    customer_headers: dict[str, str],
    customer_user: User,
    active_reward: Reward,
    db_session: AsyncSession,
):
    """Customer with balance less than points_required receives HTTP 400."""
    # Fund customer with only 50 points (reward requires 150)
    await fund_wallet(db_session, customer_user.id, amount=50)

    url = REDEEM_URL_TEMPLATE.format(reward_id=active_reward.id)
    resp = await client.post(url, headers=customer_headers)
    assert resp.status_code == 400
    assert "insufficient wallet balance" in resp.json()["detail"].lower()

    # Verify wallet balance unchanged
    wallet = (await db_session.execute(select(Wallet).where(Wallet.customer_id == customer_user.id))).scalar_one()
    assert wallet.balance == 50

    # Verify stock unchanged
    reward = (await db_session.execute(select(Reward).where(Reward.id == active_reward.id))).scalar_one()
    assert reward.stock_quantity == active_reward.stock_quantity


@pytest.mark.asyncio
async def test_redemption_out_of_stock_rejected(
    client: AsyncClient,
    customer_headers: dict[str, str],
    customer_user: User,
    db_session: AsyncSession,
):
    """Redeeming an out-of-stock reward (stock=0) receives HTTP 400."""
    out_of_stock_reward = Reward(
        id=uuid.uuid4(),
        name="Rare Commemorative Coin",
        points_required=100,
        stock_quantity=0,
        status=RewardStatus.ACTIVE,
    )
    db_session.add(out_of_stock_reward)
    await db_session.commit()

    await fund_wallet(db_session, customer_user.id, amount=500)

    url = REDEEM_URL_TEMPLATE.format(reward_id=out_of_stock_reward.id)
    resp = await client.post(url, headers=customer_headers)
    assert resp.status_code == 400
    assert "out of stock" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_redemption_inactive_reward_rejected(
    client: AsyncClient,
    customer_headers: dict[str, str],
    customer_user: User,
    inactive_reward: Reward,
    db_session: AsyncSession,
):
    """Customer attempting to redeem an inactive reward receives HTTP 400."""
    await fund_wallet(db_session, customer_user.id, amount=500)

    url = REDEEM_URL_TEMPLATE.format(reward_id=inactive_reward.id)
    resp = await client.post(url, headers=customer_headers)
    assert resp.status_code == 400
    assert "inactive" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_redemption_nonexistent_reward_returns_404(
    client: AsyncClient,
    customer_headers: dict[str, str],
    customer_user: User,
    db_session: AsyncSession,
):
    """Random non-existent reward UUID returns 404."""
    await fund_wallet(db_session, customer_user.id, amount=500)
    url = REDEEM_URL_TEMPLATE.format(reward_id=uuid.uuid4())
    resp = await client.post(url, headers=customer_headers)
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_redemption_financial_integrity_ledger_reconciliation(
    client: AsyncClient,
    customer_headers: dict[str, str],
    customer_user: User,
    active_reward: Reward,
    db_session: AsyncSession,
):
    """
    CRITICAL FINANCIAL INVARIANT:
      wallet.balance == SUM(wallet_transactions.amount)
    Remains valid across multiple credit and debit transactions.
    """
    # 1. Credit 600 points
    await fund_wallet(db_session, customer_user.id, amount=600)

    # 2. Redeem reward (150 points)
    url = REDEEM_URL_TEMPLATE.format(reward_id=active_reward.id)
    resp1 = await client.post(url, headers=customer_headers)
    assert resp1.status_code == 200

    # 3. Redeem reward a second time (150 points)
    resp2 = await client.post(url, headers=customer_headers)
    assert resp2.status_code == 200

    # 4. Check reconciliation function
    is_reconciled, balance, ledger_sum = await reconcile_wallet_ledger(db_session, customer_user.id)
    assert is_reconciled is True
    assert balance == 300
    assert ledger_sum == 300  # 600 - 150 - 150 = 300


@pytest.mark.asyncio
async def test_redemption_idempotency_same_key_same_request_replays(
    client: AsyncClient,
    customer_headers: dict[str, str],
    customer_user: User,
    active_reward: Reward,
    db_session: AsyncSession,
):
    """
    Network drop recovery: Submitting the same Idempotency-Key twice for the same reward:
    - First request executes redemption (HTTP 200).
    - Second request returns the exact same redemption receipt (HTTP 200).
    - ZERO additional points debited.
    - ZERO additional stock decremented.
    """
    await fund_wallet(db_session, customer_user.id, amount=500)
    idempotency_key = "idemp-req-unique-token-12345"

    headers_with_idemp = {**customer_headers, "Idempotency-Key": idempotency_key}
    url = REDEEM_URL_TEMPLATE.format(reward_id=active_reward.id)

    # First attempt
    resp1 = await client.post(url, headers=headers_with_idemp)
    assert resp1.status_code == 200
    data1 = resp1.json()

    # Second attempt (replay)
    resp2 = await client.post(url, headers=headers_with_idemp)
    assert resp2.status_code == 200
    data2 = resp2.json()

    # Receipts match
    assert data1["redemption_id"] == data2["redemption_id"]
    assert data1["points_spent"] == data2["points_spent"]
    assert data1["remaining_balance"] == data2["remaining_balance"]
    assert "already successfully redeemed" in data2["message"].lower()

    # Assert exactly 1 redemption record exists for this idempotency key
    redemptions = (await db_session.execute(
        select(Redemption).where(Redemption.idempotency_key == idempotency_key)
    )).scalars().all()
    assert len(redemptions) == 1

    # Assert stock decremented only once (10 -> 9)
    reward = (await db_session.execute(select(Reward).where(Reward.id == active_reward.id))).scalar_one()
    assert reward.stock_quantity == 9
    assert reward.redeemed_count == 1


@pytest.mark.asyncio
async def test_redemption_idempotency_same_key_different_request_conflict(
    client: AsyncClient,
    customer_headers: dict[str, str],
    customer_user: User,
    active_reward: Reward,
    db_session: AsyncSession,
):
    """Reusing the same Idempotency-Key for a different reward returns HTTP 409 Conflict."""
    second_reward = Reward(
        id=uuid.uuid4(),
        name="Factory Winter Jacket",
        points_required=200,
        stock_quantity=5,
        status=RewardStatus.ACTIVE,
    )
    db_session.add(second_reward)
    await db_session.commit()

    await fund_wallet(db_session, customer_user.id, amount=600)
    reused_key = "idemp-key-shared-collision"

    # First request for reward 1
    url1 = REDEEM_URL_TEMPLATE.format(reward_id=active_reward.id)
    resp1 = await client.post(url1, headers={**customer_headers, "Idempotency-Key": reused_key})
    assert resp1.status_code == 200

    # Second request with SAME key for reward 2
    url2 = REDEEM_URL_TEMPLATE.format(reward_id=second_reward.id)
    resp2 = await client.post(url2, headers={**customer_headers, "Idempotency-Key": reused_key})
    assert resp2.status_code == 409
    assert "already been used for a different redemption request" in resp2.json()["detail"].lower()


@pytest.mark.asyncio
async def test_redemption_role_restrictions(
    client: AsyncClient,
    admin_headers: dict[str, str],
    active_reward: Reward,
):
    """Admin users cannot invoke customer redemption endpoint (HTTP 403); Anon returns 401."""
    url = REDEEM_URL_TEMPLATE.format(reward_id=active_reward.id)

    # Unauthenticated
    resp_anon = await client.post(url)
    assert resp_anon.status_code == 401

    # Admin role
    resp_admin = await client.post(url, headers=admin_headers)
    assert resp_admin.status_code == 403


@pytest.mark.asyncio
async def test_redemption_last_stock_sequential_exhaustion(
    client: AsyncClient,
    customer_headers: dict[str, str],
    second_customer_headers: dict[str, str],
    customer_user: User,
    second_customer_user: User,
    db_session: AsyncSession,
):
    """
    When exactly 1 unit of a reward remains:
    - Customer A successfully redeems the last unit.
    - Customer B immediately receives HTTP 400 (Out of stock).
    - Stock quantity becomes 0; stock is never negative.
    """
    last_item_reward = Reward(
        id=uuid.uuid4(),
        name="Last Available Titanium Watch",
        points_required=100,
        stock_quantity=1,
        reward_type=RewardType.DIGITAL_VOUCHER,
        status=RewardStatus.ACTIVE,
    )
    db_session.add(last_item_reward)
    await db_session.commit()

    # Fund both customers
    await fund_wallet(db_session, customer_user.id, amount=300)
    await fund_wallet(db_session, second_customer_user.id, amount=300)

    url = REDEEM_URL_TEMPLATE.format(reward_id=last_item_reward.id)

    # Customer A claims last unit
    resp_a = await client.post(url, headers=customer_headers)
    assert resp_a.status_code == 200

    # Customer B attempts to claim depleted unit
    resp_b = await client.post(url, headers=second_customer_headers)
    assert resp_b.status_code == 400
    assert "out of stock" in resp_b.json()["detail"].lower()

    # Verify stock is exactly 0 and Customer B was not charged
    final_reward = (await db_session.execute(select(Reward).where(Reward.id == last_item_reward.id))).scalar_one()
    assert final_reward.stock_quantity == 0
    assert final_reward.redeemed_count == 1

    wallet_b = (await db_session.execute(select(Wallet).where(Wallet.customer_id == second_customer_user.id))).scalar_one()
    assert wallet_b.balance == 300  # Customer B balance preserved intact
