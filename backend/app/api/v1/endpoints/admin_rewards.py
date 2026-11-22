"""
Admin Reward Catalog Management Endpoints (/api/v1/admin/rewards).
"""

import math
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_admin
from app.db.session import get_db
from app.models.reward import RewardStatus
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.reward import (
    RewardCreate,
    RewardResponse,
    RewardStatusUpdate,
    RewardUpdate,
)
from app.services import reward_service

router = APIRouter(prefix="/admin/rewards", tags=["Admin Rewards"])


@router.post(
    "",
    response_model=RewardResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new reward",
    description="Registers a new reward in the catalog. Requires active ADMIN role.",
)
async def create_reward(
    payload: RewardCreate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_current_active_admin),
) -> RewardResponse:
    reward = await reward_service.create_reward(db=db, payload=payload, admin_id=admin.id)
    await db.commit()
    await db.refresh(reward)
    return RewardResponse.model_validate(reward)


@router.get(
    "",
    response_model=PaginatedResponse[RewardResponse],
    summary="List rewards for admin",
    description="Retrieves a paginated list of catalog rewards with search and status filtering.",
)
async def list_rewards(
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
    search: Optional[str] = Query(default=None, description="Search keyword across reward name"),
    status: Optional[RewardStatus] = Query(default=None, description="Filter by ACTIVE or INACTIVE"),
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(get_current_active_admin),
) -> PaginatedResponse[RewardResponse]:
    items, total = await reward_service.list_rewards_admin(
        db=db,
        page=page,
        page_size=page_size,
        search=search,
        status=status,
    )
    total_pages = math.ceil(total / page_size) if total > 0 else 1
    return PaginatedResponse[RewardResponse](
        items=[RewardResponse.model_validate(r) for r in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=total_pages,
    )


@router.get(
    "/{reward_id}",
    response_model=RewardResponse,
    summary="Get reward details",
    description="Retrieves full reward metadata including stock and redeemed counts.",
)
async def get_reward(
    reward_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(get_current_active_admin),
) -> RewardResponse:
    reward = await reward_service.get_reward_by_id(db=db, reward_id=reward_id)
    return RewardResponse.model_validate(reward)


@router.put(
    "/{reward_id}",
    response_model=RewardResponse,
    summary="Update reward",
    description="Updates reward title, description, points required, or stock quantity.",
)
async def update_reward(
    reward_id: uuid.UUID,
    payload: RewardUpdate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_current_active_admin),
) -> RewardResponse:
    reward = await reward_service.update_reward(
        db=db, reward_id=reward_id, payload=payload, admin_id=admin.id
    )
    await db.commit()
    await db.refresh(reward)
    return RewardResponse.model_validate(reward)


@router.patch(
    "/{reward_id}/status",
    response_model=RewardResponse,
    summary="Update reward status",
    description="Activates or deactivates a reward item.",
)
async def update_reward_status(
    reward_id: uuid.UUID,
    payload: RewardStatusUpdate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_current_active_admin),
) -> RewardResponse:
    reward = await reward_service.update_reward_status(
        db=db, reward_id=reward_id, new_status=payload.status, admin_id=admin.id
    )
    await db.commit()
    await db.refresh(reward)
    return RewardResponse.model_validate(reward)


@router.delete(
    "/{reward_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete reward",
    description="Safely removes a reward from the catalog. Rejected if redemption history exists.",
)
async def delete_reward(
    reward_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_current_active_admin),
) -> None:
    await reward_service.delete_reward(db=db, reward_id=reward_id, admin_id=admin.id)
    await db.commit()
