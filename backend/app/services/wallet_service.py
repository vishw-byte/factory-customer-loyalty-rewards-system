"""
Customer Wallet and Append-Only Transaction Ledger Service.

Financial Invariant:
  wallet.balance == SUM(wallet_transactions.amount)
"""

from datetime import datetime, timezone
import logging
import math
from typing import Optional
import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.wallet import TransactionType, Wallet, WalletTransaction
from app.schemas.wallet import (
    PaginatedWalletTransactionsResponse,
    WalletResponse,
    WalletTransactionResponse,
)

logger = logging.getLogger(__name__)


async def get_or_create_wallet(db: AsyncSession, customer_id: uuid.UUID) -> Wallet:
    """Fetch the customer's wallet or create one if it does not exist."""
    stmt = select(Wallet).where(Wallet.customer_id == customer_id)
    res = await db.execute(stmt)
    wallet = res.scalar_one_or_none()
    if wallet is None:
        wallet = Wallet(
            customer_id=customer_id,
            balance=0,
            lifetime_earned=0,
            lifetime_redeemed=0,
            updated_at=datetime.now(timezone.utc),
        )
        db.add(wallet)
        await db.commit()
        await db.refresh(wallet)
    return wallet


async def reconcile_wallet_ledger(
    db: AsyncSession, customer_id: uuid.UUID
) -> tuple[bool, int, int]:
    """
    Dedicated financial reconciliation helper:
    Asserts mathematical invariant: wallet.balance == SUM(wallet_transactions.amount)
    Returns: (is_reconciled, wallet_balance, ledger_sum)
    """
    wallet = await get_or_create_wallet(db, customer_id)
    sum_stmt = select(func.coalesce(func.sum(WalletTransaction.amount), 0)).where(
        WalletTransaction.wallet_id == wallet.id
    )
    sum_res = await db.execute(sum_stmt)
    ledger_sum = sum_res.scalar_one()
    is_reconciled = (wallet.balance == ledger_sum)
    if not is_reconciled:
        logger.critical(
            "FINANCIAL INVARIANT VIOLATION for customer %s! wallet.balance=%s != ledger_sum=%s",
            customer_id,
            wallet.balance,
            ledger_sum,
        )
    return is_reconciled, wallet.balance, ledger_sum


async def get_customer_wallet(db: AsyncSession, customer_id: uuid.UUID) -> WalletResponse:
    """
    Get customer wallet and verify the financial integrity invariant:
      wallet.balance == SUM(wallet_transactions.amount)
    """
    wallet = await get_or_create_wallet(db, customer_id)

    # Invariant verification check against the append-only ledger
    sum_stmt = select(func.coalesce(func.sum(WalletTransaction.amount), 0)).where(
        WalletTransaction.wallet_id == wallet.id
    )
    sum_res = await db.execute(sum_stmt)
    ledger_sum = sum_res.scalar_one()

    if ledger_sum != wallet.balance:
        logger.critical(
            "FINANCIAL INVARIANT MISMATCH for customer %s! wallet.balance=%s != SUM(transactions)=%s",
            customer_id,
            wallet.balance,
            ledger_sum,
        )

    return WalletResponse.model_validate(wallet)


async def get_customer_wallet_transactions(
    db: AsyncSession,
    customer_id: uuid.UUID,
    page: int = 1,
    page_size: int = 20,
    transaction_type: Optional[TransactionType] = None,
) -> PaginatedWalletTransactionsResponse:
    """Retrieve paginated transactions for a customer's wallet ordered newest first."""
    wallet = await get_or_create_wallet(db, customer_id)

    base_query = select(WalletTransaction).where(WalletTransaction.wallet_id == wallet.id)
    if transaction_type is not None:
        base_query = base_query.where(WalletTransaction.transaction_type == transaction_type)

    # Total count
    count_query = select(func.count()).select_from(base_query.subquery())
    count_res = await db.execute(count_query)
    total = count_res.scalar_one()

    # Paged query
    offset = (page - 1) * page_size
    paged_query = (
        base_query
        .order_by(WalletTransaction.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    res = await db.execute(paged_query)
    transactions = res.scalars().all()

    total_pages = math.ceil(total / page_size) if total > 0 else 0

    return PaginatedWalletTransactionsResponse(
        items=[WalletTransactionResponse.model_validate(t) for t in transactions],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )
