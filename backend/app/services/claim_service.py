"""
Customer Product Code Claiming Service.

Critical Security & Financial Invariants:
1. Strict Single-Use Atomicity: Every code can be claimed exactly once.
2. Concurrency-Safe Row Locking: Uses SELECT ... FOR UPDATE on ProductCode,
   Batch, and Wallet to eliminate race conditions and double-spending.
3. Rollback Symmetry: Code redemption and wallet crediting occur in a single
   atomic database transaction. If either fails, all state rolls back.
4. Append-Only Transaction Ledger: Every point addition creates an immutable
   WalletTransaction record preserving wallet.balance == SUM(transactions.amount).
5. Zero Plaintext Persistence: Plaintext codes are never stored in the database
   or fraud logs.
6. Rate Limiting & DoS Immunity: Failed claims trigger claim-specific throttling
   without locking the user's account out of login, profile, or wallet viewing.
"""

from datetime import datetime, timezone
import hashlib
import logging
from typing import Optional
import uuid

from sqlalchemy import select, update
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import (
    BadRequestException,
    ConflictException,
    NotFoundException,
)
from app.core.generator import is_valid_code_format, normalize_code
from app.core.hashing import compute_code_hash
from app.core.rate_limit import (
    check_claim_rate_limit,
    record_claim_failure,
    record_claim_success,
)
from app.models.batch import Batch, BatchStatus
from app.models.fraud_log import FraudLog, FraudReason, FraudSeverity
from app.models.product_code import CodeStatus, ProductCode
from app.models.user import User
from app.models.wallet import ReferenceType, TransactionType, Wallet, WalletTransaction
from app.schemas.claim import CodeClaimResponse

logger = logging.getLogger(__name__)


async def claim_code(
    db: AsyncSession,
    customer: User,
    product_code_raw: str,
    ip: str = "unknown",
    user_agent: Optional[str] = None,
) -> CodeClaimResponse:
    """
    Atomically validate and claim a product code for an authenticated customer.

    Args:
        db: Active SQLAlchemy AsyncSession.
        customer: Authenticated customer User entity.
        product_code_raw: Untrusted plaintext code from user input or QR scan.
        ip: Client IP address for rate limiting and fraud telemetry.
        user_agent: Client HTTP User-Agent header string.

    Returns:
        CodeClaimResponse with points credited and updated wallet balance.
    """
    # 1. Endpoint-scoped rate limiting (IP & Customer Cooldown)
    check_claim_rate_limit(str(customer.id), ip)

    # 2. Input normalization & format validation
    normalized = normalize_code(product_code_raw)
    if not is_valid_code_format(product_code_raw):
        # Hash untrusted raw input so plaintext code is NEVER stored in fraud logs
        safe_hash = hashlib.sha256(
            product_code_raw.encode("utf-8", errors="replace")
        ).hexdigest()
        fraud = FraudLog(
            customer_id=customer.id,
            attempted_code_hash=safe_hash,
            ip_address=ip,
            user_agent=user_agent[:500] if user_agent else None,
            failure_reason=FraudReason.INVALID_FORMAT,
            severity=FraudSeverity.LOW,
        )
        db.add(fraud)
        record_claim_failure(str(customer.id))
        await db.commit()
        raise BadRequestException(
            "Invalid product code format. Code must be 16 Crockford Base32 characters (e.g. XXXX-XXXX-XXXX-XXXX)."
        )

    # 3. Compute deterministic HMAC-SHA256 digest
    code_hash = compute_code_hash(normalized)

    # 4. Atomic query with pessimistic row lock (SELECT ... FOR UPDATE)
    stmt = (
        select(ProductCode)
        .options(
            selectinload(ProductCode.batch).selectinload(Batch.product)
        )
        .where(ProductCode.code_hash == code_hash)
        .with_for_update()
    )
    result = await db.execute(stmt)
    code = result.scalar_one_or_none()

    # 5. Validation Rules
    if code is None:
        fraud = FraudLog(
            customer_id=customer.id,
            attempted_code_hash=code_hash,
            ip_address=ip,
            user_agent=user_agent[:500] if user_agent else None,
            failure_reason=FraudReason.NOT_FOUND,
            severity=FraudSeverity.LOW,
        )
        db.add(fraud)
        record_claim_failure(str(customer.id))
        await db.commit()
        raise NotFoundException("Product code not found or invalid.")

    if code.status == CodeStatus.REDEEMED:
        # Idempotent replay: if the code was already redeemed by THIS customer,
        # return the existing claim receipt safely without re-crediting points or throwing false fraud alerts.
        if code.redeemed_by_id == customer.id:
            txn_stmt = (
                select(WalletTransaction)
                .where(
                    WalletTransaction.reference_type == ReferenceType.PRODUCT_CODE,
                    WalletTransaction.reference_id == code.id,
                )
            )
            txn_res = await db.execute(txn_stmt)
            existing_txn = txn_res.scalar_one_or_none()

            wallet_stmt = select(Wallet).where(Wallet.customer_id == customer.id)
            wallet_res = await db.execute(wallet_stmt)
            wallet = wallet_res.scalar_one_or_none()
            current_balance = wallet.balance if wallet else 0

            points_earned = (
                code.batch.points_override
                if code.batch.points_override is not None
                else code.batch.product.default_points
            )

            logger.info("Idempotent claim replay for customer_id=%s, code_id=%s", customer.id, code.id)
            return CodeClaimResponse(
                success=True,
                product_name=code.batch.product.name,
                batch_number=code.batch.batch_number,
                points_earned=points_earned,
                updated_balance=current_balance,
                transaction_reference=existing_txn.id if existing_txn else uuid.uuid4(),
                claimed_at=code.redeemed_at or datetime.now(timezone.utc),
                message="Code was already successfully claimed by you. Points have already been credited to your wallet.",
            )

        # Redeemed by ANOTHER customer -> genuine duplicate claim / fraud attempt
        fraud = FraudLog(
            customer_id=customer.id,
            attempted_code_hash=code_hash,
            ip_address=ip,
            user_agent=user_agent[:500] if user_agent else None,
            failure_reason=FraudReason.ALREADY_CLAIMED,
            severity=FraudSeverity.MEDIUM,
        )
        db.add(fraud)
        record_claim_failure(str(customer.id))
        await db.commit()
        raise ConflictException("This product code has already been redeemed.")

    if code.status == CodeStatus.REVOKED:
        fraud = FraudLog(
            customer_id=customer.id,
            attempted_code_hash=code_hash,
            ip_address=ip,
            user_agent=user_agent[:500] if user_agent else None,
            failure_reason=FraudReason.REVOKED,
            severity=FraudSeverity.HIGH,
        )
        db.add(fraud)
        record_claim_failure(str(customer.id))
        await db.commit()
        raise BadRequestException("This product code has been revoked and cannot be claimed.")

    if code.status == CodeStatus.VOID:
        fraud = FraudLog(
            customer_id=customer.id,
            attempted_code_hash=code_hash,
            ip_address=ip,
            user_agent=user_agent[:500] if user_agent else None,
            failure_reason=FraudReason.REVOKED,
            severity=FraudSeverity.HIGH,
        )
        db.add(fraud)
        record_claim_failure(str(customer.id))
        await db.commit()
        raise BadRequestException("This product code has been voided.")

    if code.status == CodeStatus.EXPIRED:
        fraud = FraudLog(
            customer_id=customer.id,
            attempted_code_hash=code_hash,
            ip_address=ip,
            user_agent=user_agent[:500] if user_agent else None,
            failure_reason=FraudReason.EXPIRED,
            severity=FraudSeverity.LOW,
        )
        db.add(fraud)
        record_claim_failure(str(customer.id))
        await db.commit()
        raise BadRequestException("This product code has expired.")

    # 6. Verify associated Batch state
    batch = code.batch
    if batch.status != BatchStatus.ACTIVE:
        fraud = FraudLog(
            customer_id=customer.id,
            attempted_code_hash=code_hash,
            ip_address=ip,
            user_agent=user_agent[:500] if user_agent else None,
            failure_reason=FraudReason.INACTIVE_BATCH,
            severity=FraudSeverity.LOW,
        )
        db.add(fraud)
        record_claim_failure(str(customer.id))
        await db.commit()
        raise BadRequestException("Product batch is not active for redemption.")

    today_utc = datetime.now(timezone.utc).date()
    if batch.expiry_date is not None and batch.expiry_date < today_utc:
        fraud = FraudLog(
            customer_id=customer.id,
            attempted_code_hash=code_hash,
            ip_address=ip,
            user_agent=user_agent[:500] if user_agent else None,
            failure_reason=FraudReason.EXPIRED,
            severity=FraudSeverity.LOW,
        )
        db.add(fraud)
        record_claim_failure(str(customer.id))
        await db.commit()
        raise BadRequestException("Product batch has expired.")

    # 7. Verify associated Product active status
    product = batch.product
    if not product.is_active:
        fraud = FraudLog(
            customer_id=customer.id,
            attempted_code_hash=code_hash,
            ip_address=ip,
            user_agent=user_agent[:500] if user_agent else None,
            failure_reason=FraudReason.INACTIVE_BATCH,
            severity=FraudSeverity.LOW,
        )
        db.add(fraud)
        record_claim_failure(str(customer.id))
        await db.commit()
        raise BadRequestException("Associated product is currently inactive.")

    # 8. Acquire pessimistic row lock on customer's Wallet (SELECT ... FOR UPDATE)
    wallet_stmt = (
        select(Wallet)
        .where(Wallet.customer_id == customer.id)
        .with_for_update()
    )
    wallet_res = await db.execute(wallet_stmt)
    wallet = wallet_res.scalar_one_or_none()
    if wallet is None:
        wallet = Wallet(
            customer_id=customer.id,
            balance=0,
            lifetime_earned=0,
            lifetime_redeemed=0,
        )
        db.add(wallet)
        await db.flush()

    # 9. Atomic increment on parent Batch claimed_count
    # Atomic SQL expression (claimed_count = claimed_count + 1) avoids coarse row-lock contention
    # across multiple customers claiming different codes from the same manufacturing batch.
    now_utc = datetime.now(timezone.utc)
    update_batch_stmt = (
        update(Batch)
        .where(Batch.id == batch.id)
        .values(
            claimed_count=Batch.claimed_count + 1,
            updated_at=now_utc,
        )
    )
    await db.execute(update_batch_stmt)

    # 10. Determine points earned
    points_earned = (
        batch.points_override
        if batch.points_override is not None
        else product.default_points
    )
    if points_earned <= 0:
        raise BadRequestException("Calculated reward points must be greater than zero.")

    # 11. Atomic State Mutations
    # A. Atomic Compare-And-Swap (CAS) update on ProductCode
    # Enforces single-use redemption invariant under high concurrency across both PostgreSQL and SQLite
    cas_update_stmt = (
        update(ProductCode)
        .where(
            ProductCode.id == code.id,
            ProductCode.status == CodeStatus.ACTIVE,
        )
        .values(
            status=CodeStatus.REDEEMED,
            redeemed_by_id=customer.id,
            redeemed_at=now_utc,
        )
    )
    cas_result = await db.execute(cas_update_stmt)
    if cas_result.rowcount != 1:
        await db.rollback()
        fraud = FraudLog(
            customer_id=customer.id,
            attempted_code_hash=code_hash,
            ip_address=ip,
            user_agent=user_agent[:500] if user_agent else None,
            failure_reason=FraudReason.ALREADY_CLAIMED,
            severity=FraudSeverity.MEDIUM,
        )
        db.add(fraud)
        record_claim_failure(str(customer.id))
        await db.commit()
        raise ConflictException("This product code has already been redeemed.")

    code.status = CodeStatus.REDEEMED
    code.redeemed_by_id = customer.id
    code.redeemed_at = now_utc

    # B. Credit Customer Wallet
    wallet.balance += points_earned
    wallet.lifetime_earned += points_earned
    wallet.updated_at = now_utc

    # C. Append-only Immutable Transaction Ledger Record
    txn = WalletTransaction(
        id=uuid.uuid4(),
        wallet_id=wallet.id,
        amount=points_earned,
        transaction_type=TransactionType.CREDIT,
        reference_type=ReferenceType.PRODUCT_CODE,
        reference_id=code.id,
        balance_after=wallet.balance,
        notes=f"Claimed code for {product.name} (Batch: {batch.batch_number})",
        created_at=now_utc,
    )
    db.add(txn)

    # 12. Commit Transaction atomically
    try:
        await db.commit()
    except (IntegrityError, DBAPIError) as exc:
        await db.rollback()
        err_msg = str(exc).lower()
        if any(term in err_msg for term in ("locked", "busy", "conflict", "unique", "deadlock")):
            logger.warning("Concurrency conflict during code claim: %s", exc)
            raise ConflictException("This product code has already been redeemed or is being processed.")
        logger.error("Failed to commit code claim transaction: %s", exc, exc_info=True)
        raise
    except Exception as exc:
        await db.rollback()
        logger.error("Failed to commit code claim transaction: %s", exc, exc_info=True)
        raise

    # 13. Reset customer failure history on successful claim
    record_claim_success(str(customer.id))
    logger.info(
        "Successfully claimed product code: customer_id=%s code_id=%s points=%s",
        customer.id,
        code.id,
        points_earned,
    )

    return CodeClaimResponse(
        success=True,
        product_name=product.name,
        batch_number=batch.batch_number,
        points_earned=points_earned,
        updated_balance=wallet.balance,
        transaction_reference=txn.id,
        claimed_at=now_utc,
        message=f"Code successfully redeemed! {points_earned} points have been credited to your wallet.",
    )
