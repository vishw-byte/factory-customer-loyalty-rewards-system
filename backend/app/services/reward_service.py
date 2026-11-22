"""
Reward Management Service (Admin & Customer).
"""

from datetime import datetime, timezone
import json
import logging
from typing import Optional
import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestException, NotFoundException
from app.models.audit_log import AuditLog
from app.models.redemption import Redemption
from app.models.reward import Reward, RewardStatus
from app.schemas.reward import RewardCreate, RewardUpdate

logger = logging.getLogger(__name__)


async def create_reward(
    db: AsyncSession, payload: RewardCreate, admin_id: uuid.UUID
) -> Reward:
    """Create a new reward item in the catalog."""
    name_clean = payload.name.strip()
    if not name_clean:
        raise BadRequestException("Reward name cannot be empty or blank.")

    if payload.points_required <= 0:
        raise BadRequestException("points_required must be strictly greater than zero.")

    if payload.stock_quantity < 0:
        raise BadRequestException("stock_quantity cannot be negative.")

    now_utc = datetime.now(timezone.utc)
    status_val = payload.status or RewardStatus.ACTIVE
    is_active_val = (status_val == RewardStatus.ACTIVE)

    reward = Reward(
        id=uuid.uuid4(),
        name=name_clean,
        description=payload.description.strip() if payload.description else None,
        image_url=payload.image_url.strip() if payload.image_url else None,
        points_required=payload.points_required,
        stock_quantity=payload.stock_quantity,
        redeemed_count=0,
        status=status_val,
        is_active=is_active_val,
        created_at=now_utc,
        updated_at=now_utc,
    )
    db.add(reward)
    await db.flush()

    audit = AuditLog(
        id=uuid.uuid4(),
        admin_id=admin_id,
        action="CREATE_REWARD",
        target_entity="REWARD",
        target_id=reward.id,
        change_diff=json.dumps({"name": reward.name, "points_required": reward.points_required, "stock": reward.stock_quantity}),
        created_at=now_utc,
    )
    db.add(audit)
    return reward


async def get_reward_by_id(db: AsyncSession, reward_id: uuid.UUID) -> Reward:
    """Fetch reward by UUID for admin inspection."""
    stmt = select(Reward).where(Reward.id == reward_id)
    res = await db.execute(stmt)
    reward = res.scalar_one_or_none()
    if reward is None:
        raise NotFoundException(f"Reward with id '{reward_id}' not found.")
    return reward


async def list_rewards_admin(
    db: AsyncSession,
    page: int = 1,
    page_size: int = 20,
    search: Optional[str] = None,
    status: Optional[RewardStatus] = None,
) -> tuple[list[Reward], int]:
    """Retrieve paginated rewards for administrators with optional filtering."""
    base_query = select(Reward)
    if search and search.strip():
        term = f"%{search.strip()}%"
        base_query = base_query.where(Reward.name.ilike(term))
    if status is not None:
        base_query = base_query.where(Reward.status == status)

    count_query = select(func.count()).select_from(base_query.subquery())
    count_res = await db.execute(count_query)
    total = count_res.scalar_one()

    offset = (page - 1) * page_size
    paged_query = base_query.order_by(Reward.created_at.desc()).offset(offset).limit(page_size)
    items_res = await db.execute(paged_query)
    items = list(items_res.scalars().all())
    return items, total


async def update_reward(
    db: AsyncSession, reward_id: uuid.UUID, payload: RewardUpdate, admin_id: uuid.UUID
) -> Reward:
    """Update reward properties (name, description, image_url, points, stock)."""
    reward = await get_reward_by_id(db, reward_id)
    diff = {}

    if payload.name is not None:
        name_clean = payload.name.strip()
        if not name_clean:
            raise BadRequestException("Reward name cannot be empty or blank.")
        diff["name"] = {"old": reward.name, "new": name_clean}
        reward.name = name_clean

    if payload.description is not None:
        desc_clean = payload.description.strip() if payload.description else None
        diff["description"] = {"old": reward.description, "new": desc_clean}
        reward.description = desc_clean

    if payload.image_url is not None:
        img_clean = payload.image_url.strip() if payload.image_url else None
        diff["image_url"] = {"old": reward.image_url, "new": img_clean}
        reward.image_url = img_clean

    if payload.points_required is not None:
        if payload.points_required <= 0:
            raise BadRequestException("points_required must be strictly greater than zero.")
        diff["points_required"] = {"old": reward.points_required, "new": payload.points_required}
        reward.points_required = payload.points_required

    if payload.stock_quantity is not None:
        if payload.stock_quantity < 0:
            raise BadRequestException("stock_quantity cannot be negative.")
        diff["stock_quantity"] = {"old": reward.stock_quantity, "new": payload.stock_quantity}
        reward.stock_quantity = payload.stock_quantity

    now_utc = datetime.now(timezone.utc)
    reward.updated_at = now_utc

    audit = AuditLog(
        id=uuid.uuid4(),
        admin_id=admin_id,
        action="UPDATE_REWARD",
        target_entity="REWARD",
        target_id=reward.id,
        change_diff=json.dumps(diff),
        created_at=now_utc,
    )
    db.add(audit)
    return reward


async def update_reward_status(
    db: AsyncSession, reward_id: uuid.UUID, new_status: RewardStatus, admin_id: uuid.UUID
) -> Reward:
    """Activate or deactivate a reward."""
    reward = await get_reward_by_id(db, reward_id)
    if reward.status == new_status:
        return reward

    old_status = reward.status
    reward.status = new_status
    reward.is_active = (new_status == RewardStatus.ACTIVE)
    now_utc = datetime.now(timezone.utc)
    reward.updated_at = now_utc

    audit = AuditLog(
        id=uuid.uuid4(),
        admin_id=admin_id,
        action="UPDATE_REWARD_STATUS",
        target_entity="REWARD",
        target_id=reward.id,
        change_diff=json.dumps({"old_status": old_status.value, "new_status": new_status.value}),
        created_at=now_utc,
    )
    db.add(audit)
    return reward


async def delete_reward(
    db: AsyncSession, reward_id: uuid.UUID, admin_id: uuid.UUID
) -> None:
    """Safe deletion of reward; rejected if redemptions already exist."""
    reward = await get_reward_by_id(db, reward_id)

    # Check for existing redemption history
    count_stmt = select(func.count(Redemption.id)).where(Redemption.reward_id == reward_id)
    redemption_count = (await db.execute(count_stmt)).scalar_one()

    if redemption_count > 0:
        raise BadRequestException(
            "Cannot delete reward with existing redemption history. Deactivate the reward instead."
        )

    now_utc = datetime.now(timezone.utc)
    audit = AuditLog(
        id=uuid.uuid4(),
        admin_id=admin_id,
        action="DELETE_REWARD",
        target_entity="REWARD",
        target_id=reward.id,
        change_diff=json.dumps({"name": reward.name}),
        created_at=now_utc,
    )
    db.add(audit)
    await db.delete(reward)


# ---------------------------------------------------------------------------
# Customer Facing Queries
# ---------------------------------------------------------------------------


async def list_customer_rewards(
    db: AsyncSession,
    page: int = 1,
    page_size: int = 20,
    search: Optional[str] = None,
) -> tuple[list[Reward], int]:
    """
    List only ACTIVE rewards for authenticated customers.
    Inactive rewards are strictly excluded.
    """
    base_query = select(Reward).where(Reward.status == RewardStatus.ACTIVE, Reward.is_active.is_(True))
    if search and search.strip():
        term = f"%{search.strip()}%"
        base_query = base_query.where(Reward.name.ilike(term))

    count_query = select(func.count()).select_from(base_query.subquery())
    count_res = await db.execute(count_query)
    total = count_res.scalar_one()

    offset = (page - 1) * page_size
    paged_query = base_query.order_by(Reward.created_at.desc()).offset(offset).limit(page_size)
    items_res = await db.execute(paged_query)
    items = list(items_res.scalars().all())
    return items, total


async def get_customer_reward(db: AsyncSession, reward_id: uuid.UUID) -> Reward:
    """
    Get reward details for customer.
    Returns details ONLY if reward is ACTIVE. Inactive/non-existent return 404.
    """
    stmt = select(Reward).where(
        Reward.id == reward_id,
        Reward.status == RewardStatus.ACTIVE,
        Reward.is_active.is_(True),
    )
    res = await db.execute(stmt)
    reward = res.scalar_one_or_none()
    if reward is None:
        raise NotFoundException("Reward not found or currently unavailable.")
    return reward
