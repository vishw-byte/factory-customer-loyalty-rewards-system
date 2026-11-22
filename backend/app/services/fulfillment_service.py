"""
Fulfillment & Order Actions Service.

Handles physical reward lifecycle, address modifications, admin status transitions,
and atomic point refunds with canonical lock ordering.

Canonical Lock Hierarchy for Point Refunds:
1. Redemption (SELECT ... FOR UPDATE)
2. Reward (SELECT ... FOR UPDATE)
3. Wallet (SELECT ... FOR UPDATE)
"""

from datetime import datetime, timezone
import json
import logging
from typing import Optional, Tuple
import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import (
    BadRequestException,
    ConflictException,
    NotFoundException,
)
from app.models.audit_log import AuditLog
from app.models.redemption import Redemption, RedemptionStatus
from app.models.reward import Reward
from app.models.user import User
from app.models.wallet import (
    ReferenceType,
    TransactionType,
    Wallet,
    WalletTransaction,
)
from app.schemas.fulfillment import (
    AdminRedemptionDetailResponse,
    AdminRedemptionResponse,
    CustomerRedemptionDetail,
    CustomerRedemptionItem,
    RedemptionCancelResponse,
)
from app.services.wallet_service import get_or_create_wallet

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Internal Refund Engine
# ---------------------------------------------------------------------------


async def _execute_redemption_refund(
    db: AsyncSession,
    redemption: Redemption,
    new_status: RedemptionStatus,
    actor_user_id: uuid.UUID,
    reason: Optional[str] = None,
    ip_address: Optional[str] = None,
) -> int:
    """
    Executes an atomic refund for a PENDING redemption.
    Enforces canonical lock ordering: Redemption (already locked) -> Reward -> Wallet.
    Guarantees idempotency by asserting no prior REFUND transaction exists.
    Enforces strict invariant validation without silent clamping.
    Restocks reward inventory and creates an immutable REFUND transaction.
    Returns the new wallet balance.
    """
    now_utc = datetime.now(timezone.utc)
    points_to_refund = redemption.points_spent

    # 1. Precondition: Refund points must be strictly positive
    if points_to_refund <= 0:
        raise BadRequestException("Refund amount must be strictly greater than zero.")

    # 2. Canonical Lock Step 1 & Double-refund prevention check
    dup_refund_stmt = select(WalletTransaction).where(
        WalletTransaction.reference_type == ReferenceType.REDEMPTION,
        WalletTransaction.reference_id == redemption.id,
        WalletTransaction.transaction_type == TransactionType.REFUND,
    )
    dup_refund = (await db.execute(dup_refund_stmt)).scalar_one_or_none()
    if dup_refund is not None:
        raise ConflictException("Redemption has already been refunded.")

    # 3. Canonical Lock Step 2: Reward (SELECT ... FOR UPDATE)
    reward_stmt = select(Reward).where(Reward.id == redemption.reward_id).with_for_update()
    reward = (await db.execute(reward_stmt)).scalar_one_or_none()
    if reward is not None:
        if reward.redeemed_count < 1:
            raise BadRequestException(
                f"Inventory accounting violation: reward {reward.id} redeemed_count ({reward.redeemed_count}) is less than 1."
            )

    # 4. Canonical Lock Step 3: Customer Wallet (SELECT ... FOR UPDATE)
    wallet_stmt = select(Wallet).where(Wallet.customer_id == redemption.customer_id).with_for_update()
    wallet = (await db.execute(wallet_stmt)).scalar_one_or_none()
    if wallet is None:
        wallet = await get_or_create_wallet(db, redemption.customer_id)
        wallet = (await db.execute(wallet_stmt)).scalar_one()

    # Precondition: Verify wallet ownership matches redemption customer
    if wallet.customer_id != redemption.customer_id:
        raise BadRequestException("Redemption customer does not match wallet owner.")

    # Precondition: Verify lifetime_redeemed is sufficient (no silent clamping)
    if wallet.lifetime_redeemed < points_to_refund:
        raise BadRequestException(
            f"Financial accounting violation: wallet lifetime_redeemed ({wallet.lifetime_redeemed}) is less than refund points ({points_to_refund})."
        )

    # 5. Atomic Inventory Restock (Strict decrement without silent clamping)
    if reward is not None:
        reward.stock_quantity += 1
        reward.redeemed_count -= 1
        reward.updated_at = now_utc

    # 6. Atomic Balance Reversal (Strict decrement without silent clamping)
    wallet.balance += points_to_refund
    wallet.lifetime_redeemed -= points_to_refund
    wallet.updated_at = now_utc

    # 7. Record Immutable Positive REFUND Transaction
    refund_txn_id = uuid.uuid4()
    refund_txn = WalletTransaction(
        id=refund_txn_id,
        wallet_id=wallet.id,
        amount=points_to_refund,  # Positive amount represents refund credit
        transaction_type=TransactionType.REFUND,
        reference_type=ReferenceType.REDEMPTION,
        reference_id=redemption.id,
        balance_after=wallet.balance,
        notes=f"Points refunded for {new_status.value.lower()} redemption {redemption.id}"
        + (f": {reason}" if reason else ""),
        created_at=now_utc,
    )
    db.add(refund_txn)

    # 8. Update Redemption Entity
    redemption.status = new_status
    redemption.cancelled_at = now_utc
    redemption.updated_at = now_utc
    if new_status == RedemptionStatus.REJECTED and reason:
        redemption.rejection_reason = reason

    # 9. Write Audit Trail (Privacy-safe: no shipping address in audit log)
    audit = AuditLog(
        id=uuid.uuid4(),
        admin_id=actor_user_id,
        action="REJECT_REDEMPTION" if new_status == RedemptionStatus.REJECTED else "CANCEL_REDEMPTION",
        target_entity="redemption",
        target_id=redemption.id,
        change_diff=json.dumps(
            {
                "previous_status": RedemptionStatus.PENDING.value,
                "new_status": new_status.value,
                "points_refunded": points_to_refund,
                "reason": reason,
            }
        ),
        ip_address=ip_address,
        created_at=now_utc,
    )
    db.add(audit)

    return wallet.balance


# ---------------------------------------------------------------------------
# Admin Service Operations
# ---------------------------------------------------------------------------


async def list_redemptions_admin(
    db: AsyncSession,
    page: int = 1,
    page_size: int = 20,
    status: Optional[RedemptionStatus] = None,
    search: Optional[str] = None,
) -> Tuple[list[AdminRedemptionResponse], int]:
    """
    List redemptions with pagination, filtering by status, and keyword search.
    Privacy invariant: shipping address is strictly omitted from list results.
    """
    query = (
        select(Redemption)
        .options(selectinload(Redemption.reward), selectinload(Redemption.customer))
        .order_by(Redemption.created_at.desc())
    )

    if status is not None:
        query = query.where(Redemption.status == status)

    if search and search.strip():
        term = f"%{search.strip().lower()}%"
        query = query.join(Redemption.reward).join(Redemption.customer).where(
            or_(
                func.lower(Reward.name).like(term),
                func.lower(User.email).like(term),
            )
        )

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar_one()

    # Paginate
    offset = (page - 1) * page_size
    paged_query = query.offset(offset).limit(page_size)
    items = (await db.execute(paged_query)).scalars().all()

    response_items = [
        AdminRedemptionResponse(
            id=r.id,
            customer_id=r.customer_id,
            customer_email=r.customer.email if r.customer else None,
            reward_id=r.reward_id,
            reward_name=r.reward.name if r.reward else "Unknown Reward",
            reward_type=r.reward.reward_type.value if r.reward else "UNKNOWN",
            points_spent=r.points_spent,
            status=r.status,
            created_at=r.created_at,
            updated_at=r.updated_at,
            shipped_at=r.shipped_at,
            delivered_at=r.delivered_at,
            cancelled_at=r.cancelled_at,
        )
        for r in items
    ]
    return response_items, total


async def get_redemption_detail_admin(
    db: AsyncSession, redemption_id: uuid.UUID
) -> AdminRedemptionDetailResponse:
    """
    Retrieve full redemption details including shipping address, tracking number, and customer name.
    """
    stmt = (
        select(Redemption)
        .options(selectinload(Redemption.reward), selectinload(Redemption.customer))
        .where(Redemption.id == redemption_id)
    )
    redemption = (await db.execute(stmt)).scalar_one_or_none()
    if redemption is None:
        raise NotFoundException("Redemption not found.")

    return AdminRedemptionDetailResponse(
        id=redemption.id,
        customer_id=redemption.customer_id,
        customer_email=redemption.customer.email if redemption.customer else None,
        customer_name=redemption.customer.full_name if redemption.customer else None,
        reward_id=redemption.reward_id,
        reward_name=redemption.reward.name if redemption.reward else "Unknown Reward",
        reward_type=redemption.reward.reward_type.value if redemption.reward else "UNKNOWN",
        points_spent=redemption.points_spent,
        status=redemption.status,
        shipping_address=redemption.shipping_address,
        tracking_number=redemption.tracking_number,
        rejection_reason=redemption.rejection_reason,
        idempotency_key=redemption.idempotency_key,
        created_at=redemption.created_at,
        updated_at=redemption.updated_at,
        shipped_at=redemption.shipped_at,
        delivered_at=redemption.delivered_at,
        cancelled_at=redemption.cancelled_at,
    )


async def update_redemption_status_admin(
    db: AsyncSession,
    admin_id: uuid.UUID,
    redemption_id: uuid.UUID,
    target_status: RedemptionStatus,
    tracking_number: Optional[str] = None,
    rejection_reason: Optional[str] = None,
    notes: Optional[str] = None,
    ip_address: Optional[str] = None,
) -> AdminRedemptionDetailResponse:
    """
    Transition fulfillment status from Admin panel:
    - PENDING -> SHIPPED: sets shipped_at and optional tracking_number
    - SHIPPED -> DELIVERED: sets delivered_at
    - PENDING -> REJECTED: triggers atomic point refund & restock with mandatory reason
    """
    allowed_admin_targets = {
        RedemptionStatus.SHIPPED,
        RedemptionStatus.DELIVERED,
        RedemptionStatus.REJECTED,
    }
    if target_status not in allowed_admin_targets:
        raise BadRequestException(
            f"Invalid target status '{target_status.value}'. Must be SHIPPED, DELIVERED, or REJECTED."
        )

    # Canonical Lock Step 1: Lock Redemption row
    stmt = (
        select(Redemption)
        .options(selectinload(Redemption.reward), selectinload(Redemption.customer))
        .where(Redemption.id == redemption_id)
        .with_for_update()
    )
    redemption = (await db.execute(stmt)).scalar_one_or_none()
    if redemption is None:
        raise NotFoundException("Redemption not found.")

    current_status = redemption.status

    if current_status == target_status:
        raise BadRequestException(f"Redemption is already in {target_status.value} status.")

    if current_status in {RedemptionStatus.DELIVERED, RedemptionStatus.CANCELLED, RedemptionStatus.REJECTED}:
        raise BadRequestException(
            f"Cannot update redemption in terminal status '{current_status.value}'."
        )

    now_utc = datetime.now(timezone.utc)

    if target_status == RedemptionStatus.SHIPPED:
        if current_status != RedemptionStatus.PENDING:
            raise BadRequestException(
                f"Only PENDING redemptions can be transitioned to SHIPPED (current: {current_status.value})."
            )
        redemption.status = RedemptionStatus.SHIPPED
        redemption.shipped_at = now_utc
        redemption.updated_at = now_utc
        if tracking_number:
            redemption.tracking_number = tracking_number.strip()

        audit = AuditLog(
            id=uuid.uuid4(),
            admin_id=admin_id,
            action="SHIP_REDEMPTION",
            target_entity="redemption",
            target_id=redemption.id,
            change_diff=json.dumps(
                {
                    "previous_status": current_status.value,
                    "new_status": target_status.value,
                    "tracking_number": redemption.tracking_number,
                    "notes": notes,
                }
            ),
            ip_address=ip_address,
            created_at=now_utc,
        )
        db.add(audit)

    elif target_status == RedemptionStatus.DELIVERED:
        if current_status != RedemptionStatus.SHIPPED:
            raise BadRequestException(
                f"Only SHIPPED redemptions can be transitioned to DELIVERED (current: {current_status.value})."
            )
        redemption.status = RedemptionStatus.DELIVERED
        redemption.delivered_at = now_utc
        redemption.updated_at = now_utc

        audit = AuditLog(
            id=uuid.uuid4(),
            admin_id=admin_id,
            action="DELIVER_REDEMPTION",
            target_entity="redemption",
            target_id=redemption.id,
            change_diff=json.dumps(
                {
                    "previous_status": current_status.value,
                    "new_status": target_status.value,
                    "notes": notes,
                }
            ),
            ip_address=ip_address,
            created_at=now_utc,
        )
        db.add(audit)

    elif target_status == RedemptionStatus.REJECTED:
        if current_status != RedemptionStatus.PENDING:
            raise BadRequestException(
                f"Only PENDING redemptions can be rejected (current: {current_status.value})."
            )
        effective_reason = (rejection_reason or notes or "").strip()
        if not effective_reason:
            raise BadRequestException("Rejection reason is mandatory when rejecting a redemption.")

        # Execute atomic refund with mandatory reason
        await _execute_redemption_refund(
            db=db,
            redemption=redemption,
            new_status=RedemptionStatus.REJECTED,
            actor_user_id=admin_id,
            reason=effective_reason,
            ip_address=ip_address,
        )

    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        err_str = str(exc).lower()
        if "uq_single_refund_per_redemption" in err_str:
            raise ConflictException("Redemption has already been refunded.")
        raise
    except Exception:
        await db.rollback()
        raise

    await db.refresh(redemption)

    return AdminRedemptionDetailResponse(
        id=redemption.id,
        customer_id=redemption.customer_id,
        customer_email=redemption.customer.email if redemption.customer else None,
        customer_name=redemption.customer.full_name if redemption.customer else None,
        reward_id=redemption.reward_id,
        reward_name=redemption.reward.name if redemption.reward else "Unknown Reward",
        reward_type=redemption.reward.reward_type.value if redemption.reward else "UNKNOWN",
        points_spent=redemption.points_spent,
        status=redemption.status,
        shipping_address=redemption.shipping_address,
        tracking_number=redemption.tracking_number,
        rejection_reason=redemption.rejection_reason,
        idempotency_key=redemption.idempotency_key,
        created_at=redemption.created_at,
        updated_at=redemption.updated_at,
        shipped_at=redemption.shipped_at,
        delivered_at=redemption.delivered_at,
        cancelled_at=redemption.cancelled_at,
    )


# ---------------------------------------------------------------------------
# Customer Service Operations
# ---------------------------------------------------------------------------


async def list_redemptions_customer(
    db: AsyncSession,
    customer_id: uuid.UUID,
    page: int = 1,
    page_size: int = 20,
) -> Tuple[list[CustomerRedemptionItem], int]:
    """
    List current customer's order history.
    Privacy: shipping address is omitted in list responses.
    """
    query = (
        select(Redemption)
        .options(selectinload(Redemption.reward))
        .where(Redemption.customer_id == customer_id)
        .order_by(Redemption.created_at.desc())
    )

    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar_one()

    offset = (page - 1) * page_size
    paged_query = query.offset(offset).limit(page_size)
    items = (await db.execute(paged_query)).scalars().all()

    response_items = [
        CustomerRedemptionItem(
            id=r.id,
            reward_id=r.reward_id,
            reward_name=r.reward.name if r.reward else "Unknown Reward",
            reward_type=r.reward.reward_type.value if r.reward else "UNKNOWN",
            points_spent=r.points_spent,
            status=r.status,
            created_at=r.created_at,
            updated_at=r.updated_at,
            shipped_at=r.shipped_at,
            delivered_at=r.delivered_at,
            cancelled_at=r.cancelled_at,
        )
        for r in items
    ]
    return response_items, total


async def get_redemption_detail_customer(
    db: AsyncSession, customer_id: uuid.UUID, redemption_id: uuid.UUID
) -> CustomerRedemptionDetail:
    """
    Get customer order details. Anti-enumeration: returns 404 if not found or belongs to another customer.
    """
    stmt = (
        select(Redemption)
        .options(selectinload(Redemption.reward))
        .where(Redemption.id == redemption_id, Redemption.customer_id == customer_id)
    )
    redemption = (await db.execute(stmt)).scalar_one_or_none()
    if redemption is None:
        raise NotFoundException("Redemption not found.")

    return CustomerRedemptionDetail(
        id=redemption.id,
        reward_id=redemption.reward_id,
        reward_name=redemption.reward.name if redemption.reward else "Unknown Reward",
        reward_type=redemption.reward.reward_type.value if redemption.reward else "UNKNOWN",
        points_spent=redemption.points_spent,
        status=redemption.status,
        shipping_address=redemption.shipping_address,
        tracking_number=redemption.tracking_number,
        rejection_reason=redemption.rejection_reason,
        created_at=redemption.created_at,
        updated_at=redemption.updated_at,
        shipped_at=redemption.shipped_at,
        delivered_at=redemption.delivered_at,
        cancelled_at=redemption.cancelled_at,
    )


async def update_shipping_address_customer(
    db: AsyncSession,
    customer_id: uuid.UUID,
    redemption_id: uuid.UUID,
    new_shipping_address: str,
    ip_address: Optional[str] = None,
) -> CustomerRedemptionDetail:
    """
    Update shipping address while order is in PENDING status.
    Rejects update if order has transitioned to SHIPPED, DELIVERED, CANCELLED, or REJECTED.
    """
    clean_address = new_shipping_address.strip()
    if not clean_address or len(clean_address) < 10 or clean_address.upper() == "N/A":
        raise BadRequestException(
            "Shipping address must be at least 10 characters and cannot be blank or 'N/A'."
        )

    stmt = (
        select(Redemption)
        .options(selectinload(Redemption.reward))
        .where(Redemption.id == redemption_id, Redemption.customer_id == customer_id)
        .with_for_update()
    )
    redemption = (await db.execute(stmt)).scalar_one_or_none()
    if redemption is None:
        raise NotFoundException("Redemption not found.")

    if redemption.status != RedemptionStatus.PENDING:
        raise BadRequestException(
            f"Shipping address can only be updated while order is in PENDING status (current: {redemption.status.value})."
        )

    now_utc = datetime.now(timezone.utc)
    redemption.shipping_address = clean_address
    redemption.updated_at = now_utc

    # Audit log (Privacy: address text omitted from change diff)
    audit = AuditLog(
        id=uuid.uuid4(),
        admin_id=customer_id,
        action="UPDATE_SHIPPING_ADDRESS",
        target_entity="redemption",
        target_id=redemption.id,
        change_diff=json.dumps(
            {
                "status": redemption.status.value,
                "address_length": len(clean_address),
            }
        ),
        ip_address=ip_address,
        created_at=now_utc,
    )
    db.add(audit)

    await db.commit()
    await db.refresh(redemption)

    return CustomerRedemptionDetail(
        id=redemption.id,
        reward_id=redemption.reward_id,
        reward_name=redemption.reward.name if redemption.reward else "Unknown Reward",
        reward_type=redemption.reward.reward_type.value if redemption.reward else "UNKNOWN",
        points_spent=redemption.points_spent,
        status=redemption.status,
        shipping_address=redemption.shipping_address,
        tracking_number=redemption.tracking_number,
        rejection_reason=redemption.rejection_reason,
        created_at=redemption.created_at,
        updated_at=redemption.updated_at,
        shipped_at=redemption.shipped_at,
        delivered_at=redemption.delivered_at,
        cancelled_at=redemption.cancelled_at,
    )


async def cancel_redemption_customer(
    db: AsyncSession,
    customer_id: uuid.UUID,
    redemption_id: uuid.UUID,
    ip_address: Optional[str] = None,
) -> RedemptionCancelResponse:
    """
    Cancel a PENDING order by customer.
    Reverses points to customer wallet, restocks reward inventory,
    creates an immutable REFUND transaction, and updates order to CANCELLED.
    """
    stmt = (
        select(Redemption)
        .where(Redemption.id == redemption_id, Redemption.customer_id == customer_id)
        .with_for_update()
    )
    redemption = (await db.execute(stmt)).scalar_one_or_none()
    if redemption is None:
        raise NotFoundException("Redemption not found.")

    if redemption.status != RedemptionStatus.PENDING:
        raise BadRequestException(
            f"Only PENDING orders can be cancelled (current: {redemption.status.value})."
        )

    new_balance = await _execute_redemption_refund(
        db=db,
        redemption=redemption,
        new_status=RedemptionStatus.CANCELLED,
        actor_user_id=customer_id,
        reason="Customer self-cancellation",
        ip_address=ip_address,
    )

    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        err_str = str(exc).lower()
        if "uq_single_refund_per_redemption" in err_str:
            raise ConflictException("Redemption has already been refunded.")
        raise
    except Exception:
        await db.rollback()
        raise

    return RedemptionCancelResponse(
        success=True,
        redemption_id=redemption.id,
        status=RedemptionStatus.CANCELLED,
        refunded_points=redemption.points_spent,
        new_balance=new_balance,
        message="Redemption successfully cancelled and points refunded.",
    )
