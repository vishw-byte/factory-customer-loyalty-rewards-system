"""Admin production batch management endpoints (/api/v1/admin/batches)."""

import math
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_admin
from app.db.session import get_db
from app.models.batch import BatchStatus
from app.models.user import User
from app.schemas.batch import (
    BatchCreate,
    BatchResponse,
    BatchStatusUpdate,
    BatchUpdate,
)
from app.schemas.code import (
    CodeGenerateRequest,
    CodeGenerateResponse,
    CodeResponse,
    ExportFinalizeResponse,
    ExportStatusResponse,
)
from app.schemas.common import PaginatedResponse
from app.services import batch_service, code_service
from app.core.rate_limit import get_client_ip
from fastapi import Request

router = APIRouter(prefix="/admin/batches", tags=["Admin Batches"])


@router.post(
    "",
    response_model=BatchResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new production batch",
    description="Schedules a new manufacturing production run for an active product. Requires active ADMIN role.",
)
async def create_batch(
    payload: BatchCreate,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(get_current_active_admin),
) -> BatchResponse:
    batch = await batch_service.create_batch(db=db, payload=payload)
    await db.commit()
    await db.refresh(batch, ["product"])
    return BatchResponse.model_validate(batch)


@router.get(
    "",
    response_model=PaginatedResponse[BatchResponse],
    summary="List production batches with filtering & pagination",
    description="Retrieves a paginated list of batches with optional product ID, status, and batch number filtering.",
)
async def list_batches(
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
    product_id: Optional[uuid.UUID] = Query(default=None, description="Filter by associated product UUID"),
    status: Optional[BatchStatus] = Query(default=None, description="Filter by batch status"),
    search: Optional[str] = Query(default=None, description="Search term for batch number"),
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(get_current_active_admin),
) -> PaginatedResponse[BatchResponse]:
    items, total = await batch_service.list_batches(
        db=db,
        page=page,
        page_size=page_size,
        product_id=product_id,
        status=status,
        search=search,
    )
    pages = math.ceil(total / page_size) if total > 0 else 0
    return PaginatedResponse[BatchResponse](
        items=[BatchResponse.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@router.get(
    "/{batch_id}",
    response_model=BatchResponse,
    summary="Get batch details",
    description="Retrieves full manufacturing batch details including associated product information.",
)
async def get_batch(
    batch_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(get_current_active_admin),
) -> BatchResponse:
    batch = await batch_service.get_batch(db=db, batch_id=batch_id)
    return BatchResponse.model_validate(batch)


@router.put(
    "/{batch_id}",
    response_model=BatchResponse,
    summary="Update batch parameters",
    description="Updates batch quantity, manufacturing/expiry dates, or points override with validation.",
)
async def update_batch(
    batch_id: uuid.UUID,
    payload: BatchUpdate,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(get_current_active_admin),
) -> BatchResponse:
    batch = await batch_service.update_batch(db=db, batch_id=batch_id, payload=payload)
    await db.commit()
    await db.refresh(batch, ["product"])
    return BatchResponse.model_validate(batch)


@router.patch(
    "/{batch_id}/status",
    response_model=BatchResponse,
    summary="Update batch lifecycle status",
    description="Transitions the batch through valid lifecycle states (DRAFT -> PENDING_GENERATION -> ACTIVE -> EXPIRED -> VOID).",
)
async def update_batch_status(
    batch_id: uuid.UUID,
    payload: BatchStatusUpdate,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(get_current_active_admin),
) -> BatchResponse:
    batch = await batch_service.update_batch_status(db=db, batch_id=batch_id, new_status=payload.status)
    await db.commit()
    await db.refresh(batch, ["product"])
    return BatchResponse.model_validate(batch)


@router.delete(
    "/{batch_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Safely delete a batch",
    description="Permanently deletes a batch only if zero product codes have been generated. Rejects deletion if codes exist.",
)
async def delete_batch(
    batch_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(get_current_active_admin),
) -> Response:
    await batch_service.delete_batch(db=db, batch_id=batch_id)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------------------
# Product Code Generation & Secure Export
# ---------------------------------------------------------------------------


@router.post(
    "/{batch_id}/generate-codes",
    response_model=CodeGenerateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate cryptographically secure product codes",
    description=(
        "Generates unique Crockford Base32 product codes using CSPRNG entropy. "
        "Stores keyed HMAC-SHA256 digests in database. Stages plaintext codes "
        "in memory for one-time packaging print manifest download."
    ),
)
async def generate_codes(
    batch_id: uuid.UUID,
    payload: CodeGenerateRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_current_active_admin),
) -> CodeGenerateResponse:
    ip = get_client_ip(request)
    batch, count = await code_service.generate_batch_codes(
        db=db,
        batch_id=batch_id,
        quantity=payload.quantity,
        admin_id=admin.id,
        reference=payload.reference,
        ip_address=ip,
    )
    await db.commit()
    await db.refresh(batch)

    return CodeGenerateResponse(
        batch_id=batch.id,
        batch_number=batch.batch_number,
        codes_generated=count,
        total_batch_generated=batch.generated_count,
        remaining_batch_capacity=batch.quantity - batch.generated_count,
        message=f"Successfully generated {count} codes for batch {batch.batch_number}. One-time export is ready.",
    )


@router.get(
    "/{batch_id}/codes/export",
    summary="Secure packaging manifest download",
    description=(
        "Streams the packaging manifest CSV (serial_number, product_code, qr_payload). "
        "Encrypted with AES-256-GCM. Allows up to 3 download attempts within 24 hours "
        "to recover from network drops or interrupted downloads. Automatically purged upon exhaustion."
    ),
)
async def export_codes(
    batch_id: uuid.UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_current_active_admin),
) -> Response:
    ip = get_client_ip(request)
    csv_content, batch = await code_service.consume_batch_export_encrypted(
        db=db,
        batch_id=batch_id,
        admin_id=admin.id,
        ip_address=ip,
    )
    await db.commit()

    filename = f"batch_{batch.batch_number}_manifest.csv"
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename={filename}",
            "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
        },
    )


@router.get(
    "/{batch_id}/codes/export/status",
    response_model=ExportStatusResponse,
    summary="Check packaging manifest export status",
    description="Inspects availability, download count, max download limit, and TTL of a batch packaging manifest.",
)
async def get_export_status(
    batch_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(get_current_active_admin),
) -> ExportStatusResponse:
    status_info = await code_service.get_export_status(db=db, batch_id=batch_id)
    return ExportStatusResponse.model_validate(status_info)


@router.post(
    "/{batch_id}/codes/export/finalize",
    response_model=ExportFinalizeResponse,
    summary="Explicitly finalize and purge packaging manifest",
    description="Immediately scrubs the encrypted manifest payload from the database and terminates further downloads.",
)
async def finalize_export(
    batch_id: uuid.UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_current_active_admin),
) -> ExportFinalizeResponse:
    ip = get_client_ip(request)
    await code_service.finalize_batch_export(
        db=db,
        batch_id=batch_id,
        admin_id=admin.id,
        ip_address=ip,
    )
    await db.commit()
    return ExportFinalizeResponse(batch_id=batch_id, is_finalized=True)


@router.get(
    "/{batch_id}/codes",
    response_model=PaginatedResponse[CodeResponse],
    summary="List product codes for a batch",
    description="Retrieves code statuses and serial numbers for a batch without exposing plaintext or HMAC digests.",
)
async def list_batch_codes(
    batch_id: uuid.UUID,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(get_current_active_admin),
) -> PaginatedResponse[CodeResponse]:
    items, total = await code_service.list_codes(
        db=db,
        batch_id=batch_id,
        page=page,
        page_size=page_size,
    )
    pages = math.ceil(total / page_size) if total > 0 else 0
    return PaginatedResponse[CodeResponse](
        items=[CodeResponse.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )
