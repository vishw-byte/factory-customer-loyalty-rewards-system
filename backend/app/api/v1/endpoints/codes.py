"""Admin product code management endpoints (/api/v1/admin/codes)."""

import math
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_admin
from app.core.exceptions import BadRequestException
from app.core.rate_limit import get_client_ip
from app.db.session import get_db
from app.models.product_code import CodeStatus
from app.models.user import User
from app.schemas.code import CodeResponse, CodeRevokeResponse
from app.schemas.common import PaginatedResponse
from app.services import code_service

router = APIRouter(prefix="/admin/codes", tags=["Admin Product Codes"])


@router.get(
    "",
    response_model=PaginatedResponse[CodeResponse],
    summary="List product codes with pagination & filters",
    description="Retrieves a list of product code records without exposing plaintext codes or full HMAC digests.",
)
async def list_codes(
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
    batch_id: Optional[uuid.UUID] = Query(default=None, description="Filter by batch UUID"),
    status: Optional[str] = Query(
        default=None,
        description="Filter by code status: ACTIVE (or UNCLAIMED), REDEEMED (or CLAIMED), REVOKED, VOID, EXPIRED",
    ),
    serial_number: Optional[str] = Query(default=None, description="Filter by serial number substring"),
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(get_current_active_admin),
) -> PaginatedResponse[CodeResponse]:
    normalized_status: Optional[CodeStatus] = None
    if status is not None:
        status_key = status.strip().upper()
        if status_key in ("ACTIVE", "UNCLAIMED"):
            normalized_status = CodeStatus.ACTIVE
        elif status_key in ("REDEEMED", "CLAIMED"):
            normalized_status = CodeStatus.REDEEMED
        elif status_key == "REVOKED":
            normalized_status = CodeStatus.REVOKED
        elif status_key == "VOID":
            normalized_status = CodeStatus.VOID
        elif status_key == "EXPIRED":
            normalized_status = CodeStatus.EXPIRED
        else:
            raise BadRequestException(
                f"Invalid code status '{status}'. Valid statuses: ACTIVE (UNCLAIMED), REDEEMED (CLAIMED), REVOKED, VOID, EXPIRED."
            )

    items, total = await code_service.list_codes(
        db=db,
        page=page,
        page_size=page_size,
        batch_id=batch_id,
        status=normalized_status,
        serial_number=serial_number,
    )
    pages = math.ceil(total / page_size) if total > 0 else 0
    return PaginatedResponse[CodeResponse](
        items=[CodeResponse.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@router.get(
    "/{code_id}",
    response_model=CodeResponse,
    summary="Get product code status",
    description="Inspects the lifecycle state of a single product code by UUID.",
)
async def get_code(
    code_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(get_current_active_admin),
) -> CodeResponse:
    code = await code_service.get_code(db=db, code_id=code_id)
    return CodeResponse.model_validate(code)


@router.patch(
    "/{code_id}/revoke",
    response_model=CodeRevokeResponse,
    summary="Revoke an unclaimed product code",
    description="Marks an active (unclaimed) product code as REVOKED. Claimed codes cannot be revoked.",
)
async def revoke_code(
    code_id: uuid.UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_current_active_admin),
) -> CodeRevokeResponse:
    ip = get_client_ip(request)
    code = await code_service.revoke_code(
        db=db,
        code_id=code_id,
        admin_id=admin.id,
        ip_address=ip,
    )
    await db.commit()
    await db.refresh(code)

    return CodeRevokeResponse(
        id=code.id,
        serial_number=code.serial_number,
        status=code.status,
        revoked_at=code.revoked_at,
        message="Product code successfully revoked",
    )
