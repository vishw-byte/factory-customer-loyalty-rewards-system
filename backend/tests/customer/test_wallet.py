"""
Integration tests for Customer Wallet and Append-Only Transaction Ledger (Phase 6).
"""

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.batch import Batch
from app.models.product import Product
from app.models.user import User
from app.models.wallet import TransactionType, Wallet, WalletTransaction
from app.services import code_service

WALLET_URL = "/api/v1/customer/wallet"
TRANSACTIONS_URL = "/api/v1/customer/wallet/transactions"
CLAIM_URL = "/api/v1/customer/codes/claim"


async def _generate_and_claim_codes(
    client: AsyncClient,
    db_session: AsyncSession,
    batch: Batch,
    customer_user: User,
    customer_headers: dict[str, str],
    count: int = 3,
) -> list[str]:
    """Helper to generate and claim 'count' codes."""
    await code_service.generate_batch_codes(
        db=db_session,
        batch_id=batch.id,
        quantity=count,
        admin_id=customer_user.id,
    )
    csv_str, _ = await code_service.consume_batch_export_encrypted(
        db=db_session,
        batch_id=batch.id,
        admin_id=customer_user.id,
    )
    lines = csv_str.strip().splitlines()[1:]
    claimed = []
    for line in lines[:count]:
        code = line.split(",")[1]
        resp = await client.post(CLAIM_URL, json={"product_code": code}, headers=customer_headers)
        assert resp.status_code == 200
        claimed.append(code)
    return claimed


@pytest.mark.asyncio
async def test_get_wallet_initial_state(
    client: AsyncClient,
    customer_headers: dict[str, str],
    customer_user: User,
):
    """Newly registered customer has zero balance and zero lifetime earned/redeemed."""
    resp = await client.get(WALLET_URL, headers=customer_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["customer_id"] == str(customer_user.id)
    assert data["balance"] == 0
    assert data["lifetime_earned"] == 0
    assert data["lifetime_redeemed"] == 0


@pytest.mark.asyncio
async def test_get_wallet_transactions_pagination(
    client: AsyncClient,
    customer_headers: dict[str, str],
    customer_user: User,
    active_batch: Batch,
    db_session: AsyncSession,
):
    """Transaction history is paginated, ordered newest first."""
    await _generate_and_claim_codes(
        client, db_session, active_batch, customer_user, customer_headers, count=3
    )

    # Page 1, page_size 2
    resp1 = await client.get(f"{TRANSACTIONS_URL}?page=1&page_size=2", headers=customer_headers)
    assert resp1.status_code == 200
    data1 = resp1.json()
    assert data1["total"] == 3
    assert len(data1["items"]) == 2
    assert data1["page"] == 1
    assert data1["page_size"] == 2
    assert data1["total_pages"] == 2
    # Verify newest first balance_after
    assert data1["items"][0]["balance_after"] == 300
    assert data1["items"][1]["balance_after"] == 200

    # Page 2, page_size 2
    resp2 = await client.get(f"{TRANSACTIONS_URL}?page=2&page_size=2", headers=customer_headers)
    assert resp2.status_code == 200
    data2 = resp2.json()
    assert len(data2["items"]) == 1
    assert data2["items"][0]["balance_after"] == 100


@pytest.mark.asyncio
async def test_wallet_financial_invariant_reconciliation(
    client: AsyncClient,
    customer_headers: dict[str, str],
    customer_user: User,
    active_batch: Batch,
    db_session: AsyncSession,
):
    """
    CRITICAL FINANCIAL INVARIANT:
      wallet.balance == SUM(wallet_transactions.amount)
    """
    await _generate_and_claim_codes(
        client, db_session, active_batch, customer_user, customer_headers, count=4
    )

    wallet_res = await db_session.execute(
        select(Wallet).where(Wallet.customer_id == customer_user.id)
    )
    wallet = wallet_res.scalar_one()

    txns_res = await db_session.execute(
        select(WalletTransaction).where(WalletTransaction.wallet_id == wallet.id)
    )
    txns = txns_res.scalars().all()

    total_ledger_amount = sum(t.amount for t in txns)
    assert wallet.balance == total_ledger_amount == 400


@pytest.mark.asyncio
async def test_reconcile_wallet_ledger_audit_function(
    client: AsyncClient,
    customer_headers: dict[str, str],
    customer_user: User,
    active_batch: Batch,
    db_session: AsyncSession,
):
    """Verify dedicated audit reconciliation function detects integrity and returns status."""
    from app.services.wallet_service import reconcile_wallet_ledger

    await _generate_and_claim_codes(
        client, db_session, active_batch, customer_user, customer_headers, count=2
    )
    is_reconciled, balance, ledger_sum = await reconcile_wallet_ledger(db_session, customer_user.id)
    assert is_reconciled is True
    assert balance == ledger_sum == 200


@pytest.mark.asyncio
async def test_wallet_rbac_unauthenticated_and_admin(
    client: AsyncClient,
    admin_headers: dict[str, str],
):
    """Unauthenticated access returns 401; Admin access returns 403."""
    # Unauthenticated
    anon_resp = await client.get(WALLET_URL)
    assert anon_resp.status_code == 401

    # Admin
    admin_resp = await client.get(WALLET_URL, headers=admin_headers)
    assert admin_resp.status_code == 403
