"""Production Batch domain service for manufacturing production scheduling."""

from datetime import date
import logging
from typing import Optional, Set, Tuple
import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import BadRequestException, ConflictException, NotFoundException
from app.models.batch import Batch, BatchStatus
from app.models.product import Product
from app.models.product_code import ProductCode
from app.schemas.batch import BatchCreate, BatchUpdate

logger = logging.getLogger(__name__)

# Valid state machine transitions
ALLOWED_TRANSITIONS: dict[BatchStatus, Set[BatchStatus]] = {
    BatchStatus.DRAFT: {BatchStatus.PENDING_GENERATION, BatchStatus.VOID},
    BatchStatus.PENDING_GENERATION: {BatchStatus.DRAFT, BatchStatus.ACTIVE, BatchStatus.VOID},
    BatchStatus.ACTIVE: {BatchStatus.EXPIRED, BatchStatus.VOID},
    BatchStatus.EXPIRED: {BatchStatus.VOID},
    BatchStatus.VOID: set(),  # Terminal state
}


async def create_batch(db: AsyncSession, payload: BatchCreate) -> Batch:
    """Create a new manufacturing production batch for an active product."""
    # 1. Product must exist
    p_result = await db.execute(select(Product).where(Product.id == payload.product_id))
    product = p_result.scalar_one_or_none()
    if product is None:
        raise NotFoundException(f"Associated product with ID '{payload.product_id}' not found")

    # 2. Product must be active
    if not product.is_active:
        raise BadRequestException(f"Cannot create batch for inactive product '{product.name}' (SKU: {product.sku})")

    # 3. Batch number must be unique
    b_result = await db.execute(select(Batch).where(Batch.batch_number == payload.batch_number))
    if b_result.scalar_one_or_none() is not None:
        raise ConflictException(f"Batch with number '{payload.batch_number}' already exists")

    # 4. Quantity must be > 0 (handled by Pydantic, affirmed here)
    if payload.quantity <= 0:
        raise BadRequestException("Batch production quantity must be greater than zero")

    # 5. Manufacturing date cannot be in future
    if payload.manufacturing_date > date.today():
        raise BadRequestException("Manufacturing date cannot be in the future")

    # 6. Expiry date, if provided, must be > manufacturing date
    if payload.expiry_date is not None and payload.expiry_date <= payload.manufacturing_date:
        raise BadRequestException("Expiry date must be later than manufacturing date")

    batch = Batch(
        product_id=payload.product_id,
        batch_number=payload.batch_number,
        quantity=payload.quantity,
        generated_count=0,
        claimed_count=0,
        points_override=payload.points_override,
        status=payload.status,
        manufacturing_date=payload.manufacturing_date,
        expiry_date=payload.expiry_date,
    )
    db.add(batch)
    await db.flush()
    # Eager load product relationship for complete response
    await db.refresh(batch, ["product"])
    logger.info("Batch created: id=%s batch_number=%s product_id=%s qty=%d", batch.id, batch.batch_number, batch.product_id, batch.quantity)
    return batch


async def get_batch(db: AsyncSession, batch_id: uuid.UUID) -> Batch:
    """Retrieve production batch details including associated product."""
    result = await db.execute(
        select(Batch).options(selectinload(Batch.product)).where(Batch.id == batch_id)
    )
    batch = result.scalar_one_or_none()
    if batch is None:
        raise NotFoundException(f"Batch with ID '{batch_id}' not found")
    return batch


async def list_batches(
    db: AsyncSession,
    page: int = 1,
    page_size: int = 20,
    product_id: Optional[uuid.UUID] = None,
    status: Optional[BatchStatus] = None,
    search: Optional[str] = None,
) -> Tuple[list[Batch], int]:
    """List production batches with pagination, product filter, status filter, and batch_number search."""
    query = select(Batch).options(selectinload(Batch.product))
    count_query = select(func.count()).select_from(Batch)

    conditions = []
    if product_id is not None:
        conditions.append(Batch.product_id == product_id)
    if status is not None:
        conditions.append(Batch.status == status)
    if search and search.strip():
        term = f"%{search.strip()}%"
        conditions.append(Batch.batch_number.ilike(term))

    if conditions:
        query = query.where(*conditions)
        count_query = count_query.where(*conditions)

    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    offset = (page - 1) * page_size
    query = query.order_by(Batch.created_at.desc()).offset(offset).limit(page_size)
    items_result = await db.execute(query)
    items = list(items_result.scalars().all())

    return items, total


async def update_batch(
    db: AsyncSession,
    batch_id: uuid.UUID,
    payload: BatchUpdate,
) -> Batch:
    """Update batch parameters while respecting safety invariants."""
    result = await db.execute(
        select(Batch).where(Batch.id == batch_id).with_for_update()
    )
    batch = result.scalar_one_or_none()
    if batch is None:
        raise NotFoundException(f"Batch with ID '{batch_id}' not found")

    # 1. Batch number uniqueness check
    if payload.batch_number is not None and payload.batch_number != batch.batch_number:
        existing = await db.execute(
            select(Batch).where(Batch.batch_number == payload.batch_number, Batch.id != batch_id)
        )
        if existing.scalar_one_or_none() is not None:
            raise ConflictException(f"Batch with number '{payload.batch_number}' already exists")
        batch.batch_number = payload.batch_number

    # 2. Quantity check: cannot reduce below generated_count
    if payload.quantity is not None:
        if payload.quantity < batch.generated_count:
            raise BadRequestException(
                f"Cannot reduce batch quantity ({payload.quantity}) below already generated codes ({batch.generated_count})"
            )
        batch.quantity = payload.quantity

    # 3. Date consistency
    mfg_date = payload.manufacturing_date or batch.manufacturing_date
    exp_date = payload.expiry_date if payload.expiry_date is not None else batch.expiry_date

    if mfg_date > date.today():
        raise BadRequestException("Manufacturing date cannot be in the future")
    if exp_date is not None and exp_date <= mfg_date:
        raise BadRequestException("Expiry date must be later than manufacturing date")

    if payload.manufacturing_date is not None:
        batch.manufacturing_date = payload.manufacturing_date
    if payload.expiry_date is not None:
        batch.expiry_date = payload.expiry_date
    if payload.points_override is not None:
        batch.points_override = payload.points_override

    await db.flush()
    await db.refresh(batch, ["product"])
    logger.info("Batch updated: id=%s batch_number=%s", batch.id, batch.batch_number)
    return batch


async def update_batch_status(
    db: AsyncSession,
    batch_id: uuid.UUID,
    new_status: BatchStatus,
) -> Batch:
    """Transition batch status according to authorized state machine transitions."""
    batch = await get_batch(db, batch_id)

    if batch.status == new_status:
        return batch  # Idempotent

    allowed = ALLOWED_TRANSITIONS.get(batch.status, set())
    if new_status not in allowed:
        raise BadRequestException(
            f"Invalid status transition from {batch.status.value} to {new_status.value}. "
            f"Allowed transitions: {[s.value for s in allowed]}"
        )

    batch.status = new_status
    await db.flush()
    await db.refresh(batch, ["product"])
    logger.info("Batch status updated: id=%s status=%s", batch.id, new_status.value)
    return batch


async def delete_batch(db: AsyncSession, batch_id: uuid.UUID) -> None:
    """Safe batch deletion: strictly prevented if product codes have already been generated."""
    batch = await get_batch(db, batch_id)

    if batch.generated_count > 0:
        raise BadRequestException(
            f"Cannot delete batch '{batch.batch_number}' because {batch.generated_count} product codes have already been generated. Mark as VOID instead."
        )

    # Check database level for any child product_codes
    codes_count_res = await db.execute(
        select(func.count()).select_from(ProductCode).where(ProductCode.batch_id == batch_id)
    )
    if codes_count_res.scalar_one() > 0:
        raise BadRequestException(
            f"Cannot delete batch '{batch.batch_number}' because associated product codes exist in the database. Mark as VOID instead."
        )

    await db.delete(batch)
    await db.flush()
    logger.info("Batch deleted safely: id=%s batch_number=%s", batch_id, batch.batch_number)
