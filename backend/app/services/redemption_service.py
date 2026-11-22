"""
Customer Reward Redemption Service.

Financial Invariants & Concurrency:
1. Canonical Lock Hierarchy: Reward (FOR UPDATE) -> Wallet (FOR UPDATE) -> Ledger / Redemption (Insert)
2. Negative Debit Amount: WalletTransaction.amount == -points_required (< 0)
3. Balance Invariant: wallet.balance == SUM(wallet_transactions.amount) >= 0
4. Customer-Scoped Idempotency: Duplicate requests with same Idempotency-Key return original receipt without double debit.
"""

from datetime import datetime, timezone
import logging
from typing import Optional
import uuid

from sqlalchemy import select
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import (
    BadRequestException,
    ConflictException,
    NotFoundException,
)
from app.models.redemption import Redemption, RedemptionStatus
from app.models.reward import Reward, RewardStatus, RewardType
from app.models.user import User
from app.models.wallet import (
    ReferenceType,
    TransactionType,
    Wallet,
    WalletTransaction,
)
from app.schemas.redemption import RedemptionResponse
from app.services.wallet_service import get_or_create_wallet

logger = logging.getLogger(__name__)


async def redeem_reward(
    db: AsyncSession,
    customer: User,
    reward_id: uuid.UUID,
    idempotency_key: Optional[str] = None,
    shipping_address: Optional[str] = None,
    notes: Optional[str] = None,
) -> RedemptionResponse:
    """
    Executes customer reward redemption with atomic stock decrement and wallet debit.

    Workflow:
    1. Check customer active status.
    2. Check customer-scoped idempotency key (replay if identical, 409 if conflicting request).
    3. Lock Reward row (SELECT ... FOR UPDATE) and verify ACTIVE status and stock_quantity > 0.
    4. Lock Customer Wallet row (SELECT ... FOR UPDATE) and verify balance >= points_required.
    5. Decrement reward stock atomically and increment redeemed_count.
    6. Debit customer wallet atomically and record running balance.
    7. Create Redemption record.
    8. Create WalletTransaction with negative debit amount.
    9. Commit everything atomically in one database transaction.
    """
    clean_idempotency_key = idempotency_key.strip() if idempotency_key and idempotency_key.strip() else None

    # 1. Customer-scoped Idempotency Check
    if clean_idempotency_key:
        existing_stmt = (
            select(Redemption)
            .options(selectinload(Redemption.reward))
            .where(
                Redemption.customer_id == customer.id,
                Redemption.idempotency_key == clean_idempotency_key,
            )
        )
        existing_res = await db.execute(existing_stmt)
        existing_redemption = existing_res.scalar_one_or_none()

        if existing_redemption is not None:
            # Reusing same key for a different reward?
            if existing_redemption.reward_id != reward_id:
                raise ConflictException(
                    "Idempotency key has already been used for a different redemption request."
                )

            # Replaying original successful redemption
            wallet = await get_or_create_wallet(db, customer.id)
            txn_stmt = select(WalletTransaction).where(
                WalletTransaction.reference_type == ReferenceType.REDEMPTION,
                WalletTransaction.reference_id == existing_redemption.id,
            )
            txn = (await db.execute(txn_stmt)).scalar_one_or_none()

            logger.info(
                "Idempotent redemption replay: customer_id=%s redemption_id=%s",
                customer.id,
                existing_redemption.id,
            )
            return RedemptionResponse(
                success=True,
                redemption_id=existing_redemption.id,
                reward_id=existing_redemption.reward_id,
                reward_name=existing_redemption.reward.name,
                points_spent=existing_redemption.points_spent,
                remaining_balance=wallet.balance,
                status=existing_redemption.status.value,
                transaction_id=txn.id if txn else existing_redemption.id,
                redeemed_at=existing_redemption.created_at,
                message="Reward was already successfully redeemed. Replaying original receipt.",
            )

    # 2. Canonical Lock Step 1: Pessimistic Row Lock on Reward (SELECT ... FOR UPDATE)
    reward_stmt = (
        select(Reward)
        .where(Reward.id == reward_id)
        .with_for_update()
    )
    reward_res = await db.execute(reward_stmt)
    reward = reward_res.scalar_one_or_none()

    if reward is None:
        raise NotFoundException("Reward not found.")

    if reward.status != RewardStatus.ACTIVE or not reward.is_active:
        raise BadRequestException("Reward is currently inactive and cannot be redeemed.")

    if reward.stock_quantity <= 0:
        raise BadRequestException("Reward is out of stock.")

    # Validate shipping address for physical rewards
    clean_address = (shipping_address or "").strip()
    if reward.reward_type == RewardType.PHYSICAL_GOOD:
        if not clean_address or len(clean_address) < 10 or clean_address.upper() == "N/A":
            raise BadRequestException("Shipping address is required for physical rewards (minimum 10 characters).")
        initial_status = RedemptionStatus.PENDING
        final_address = clean_address
    else:
        initial_status = RedemptionStatus.COMPLETED
        final_address = clean_address or "N/A"

    # 3. Canonical Lock Step 2: Pessimistic Row Lock on Customer Wallet (SELECT ... FOR UPDATE)
    wallet_stmt = (
        select(Wallet)
        .where(Wallet.customer_id == customer.id)
        .with_for_update()
    )
    wallet_res = await db.execute(wallet_stmt)
    wallet = wallet_res.scalar_one_or_none()
    if wallet is None:
        wallet = await get_or_create_wallet(db, customer.id)
        wallet = (await db.execute(wallet_stmt)).scalar_one()

    # 4. Financial Invariant Check: Verify Sufficient Balance
    points_to_debit = reward.points_required
    if points_to_debit <= 0:
        raise BadRequestException("Invalid reward points configuration.")

    if wallet.balance < points_to_debit:
        raise BadRequestException(
            f"Insufficient wallet balance. Required: {points_to_debit}, Available: {wallet.balance}"
        )

    now_utc = datetime.now(timezone.utc)

    # 5. Atomic Stock Decrement & Metric Increment
    reward.stock_quantity -= 1
    reward.redeemed_count += 1
    reward.updated_at = now_utc

    # 6. Atomic Wallet Debit
    wallet.balance -= points_to_debit
    wallet.lifetime_redeemed += points_to_debit
    wallet.updated_at = now_utc

    # 7. Create Redemption Record
    redemption_id = uuid.uuid4()
    redemption = Redemption(
        id=redemption_id,
        customer_id=customer.id,
        reward_id=reward.id,
        points_spent=points_to_debit,
        status=initial_status,
        shipping_address=final_address,
        idempotency_key=clean_idempotency_key,
        created_at=now_utc,
        updated_at=now_utc,
    )
    db.add(redemption)

    # 8. Create Immutable WalletTransaction (Negative amount for DEBIT)
    txn_id = uuid.uuid4()
    txn = WalletTransaction(
        id=txn_id,
        wallet_id=wallet.id,
        amount=-points_to_debit,  # Strictly negative for debits
        transaction_type=TransactionType.DEBIT,
        reference_type=ReferenceType.REDEMPTION,
        reference_id=redemption_id,
        balance_after=wallet.balance,
        notes=f"Redeemed reward: {reward.name}",
        created_at=now_utc,
    )
    db.add(txn)

    # 9. Atomic Transaction Commit
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        err_str = str(exc).lower()
        if "uq_redemption_customer_idempotency" in err_str or "idempotency" in err_str:
            # Race condition on identical idempotency key: retrieve and replay
            replay_stmt = (
                select(Redemption)
                .options(selectinload(Redemption.reward))
                .where(
                    Redemption.customer_id == customer.id,
                    Redemption.idempotency_key == clean_idempotency_key,
                )
            )
            replay_res = await db.execute(replay_stmt)
            race_redemption = replay_res.scalar_one_or_none()
            if race_redemption:
                if race_redemption.reward_id != reward_id:
                    raise ConflictException("Idempotency key has already been used for a different redemption request.")
                curr_wallet = await get_or_create_wallet(db, customer.id)
                return RedemptionResponse(
                    success=True,
                    redemption_id=race_redemption.id,
                    reward_id=race_redemption.reward_id,
                    reward_name=race_redemption.reward.name,
                    points_spent=race_redemption.points_spent,
                    remaining_balance=curr_wallet.balance,
                    status=race_redemption.status.value,
                    transaction_id=race_redemption.id,
                    redeemed_at=race_redemption.created_at,
                    message="Reward was already successfully redeemed. Replaying original receipt.",
                )
            raise ConflictException("Concurrent request with the same idempotency key is being processed.")
        logger.error("Database integrity error during reward redemption: %s", exc)
        raise
    except (DBAPIError, Exception) as exc:
        await db.rollback()
        logger.error("Failed to commit reward redemption transaction: %s", exc, exc_info=True)
        raise

    logger.info(
        "Successfully redeemed reward: customer_id=%s reward_id=%s points=%s remaining_balance=%s",
        customer.id,
        reward.id,
        points_to_debit,
        wallet.balance,
    )

    return RedemptionResponse(
        success=True,
        redemption_id=redemption.id,
        reward_id=reward.id,
        reward_name=reward.name,
        points_spent=points_to_debit,
        remaining_balance=wallet.balance,
        status=redemption.status.value,
        transaction_id=txn.id,
        redeemed_at=now_utc,
        message=f"Reward successfully redeemed! {points_to_debit} points have been debited from your wallet.",
    )
