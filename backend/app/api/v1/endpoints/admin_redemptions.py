"""
Admin Redemption & Fulfillment Endpoints (/api/v1/admin/redemptions).
"""

import math
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_admin
from app.core.rate_limit import get_client_ip
from app.db.session import get_db
from app.models.redemption import RedemptionStatus
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.fulfillment import (
    AdminRedemptionDetailResponse,
    AdminRedemptionResponse,
    RedemptionStatusUpdate,
)
from app.services import fulfillment_service

router = APIRouter(prefix="/admin/redemptions", tags=["Admin Redemptions & Fulfillment"])


@router.get(
    "",
    response_model=PaginatedResponse[AdminRedemptionResponse],
    summary="List redemptions for admin",
    description="Retrieves a paginated list of redemptions with status filtering and search. Shipping address is omitted for privacy.",
)
async def list_redemptions(
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
    status: Optional[RedemptionStatus] = Query(default=None, description="Filter by status (PENDING, SHIPPED, DELIVERED, etc.)"),
    search: Optional[str] = Query(default=None, description="Search keyword across reward name or customer email"),
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(get_current_active_admin),
) -> PaginatedResponse[AdminRedemptionResponse]:
    items, total = await fulfillment_service.list_redemptions_admin(
        db=db,
        page=page,
        page_size=page_size,
        status=status,
        search=search,
    )
    total_pages = math.ceil(total / page_size) if total > 0 else 0
    return PaginatedResponse[AdminRedemptionResponse](
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        pages=total_pages,
    )


@router.get(
    "/{redemption_id}",
    response_model=AdminRedemptionDetailResponse,
    summary="Get redemption details for admin",
    description="Retrieves detailed redemption information including confirmed shipping address and customer name.",
)
async def get_redemption(
    redemption_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(get_current_active_admin),
) -> AdminRedemptionDetailResponse:
    return await fulfillment_service.get_redemption_detail_admin(db=db, redemption_id=redemption_id)


@router.patch(
    "/{redemption_id}/status",
    response_model=AdminRedemptionDetailResponse,
    summary="Update fulfillment status",
    description="Transitions order status: PENDING -> SHIPPED, SHIPPED -> DELIVERED, or PENDING -> REJECTED (triggers atomic point refund).",
)
async def update_status(
    redemption_id: uuid.UUID,
    payload: RedemptionStatusUpdate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_current_active_admin),
) -> AdminRedemptionDetailResponse:
    ip = get_client_ip(request)
    return await fulfillment_service.update_redemption_status_admin(
        db=db,
        admin_id=admin.id,
        redemption_id=redemption_id,
        target_status=payload.status,
        tracking_number=payload.tracking_number,
        rejection_reason=payload.rejection_reason,
        notes=payload.notes,
        ip_address=ip,
    )
