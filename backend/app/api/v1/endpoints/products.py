"""Admin product management endpoints (/api/v1/admin/products)."""

import math
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_admin
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.product import (
    ProductCreate,
    ProductResponse,
    ProductStatusUpdate,
    ProductUpdate,
)
from app.services import product_service

router = APIRouter(prefix="/admin/products", tags=["Admin Products"])


@router.post(
    "",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new product",
    description="Registers a new physical product SKU in the catalog. Requires active ADMIN role.",
)
async def create_product(
    payload: ProductCreate,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(get_current_active_admin),
) -> ProductResponse:
    product = await product_service.create_product(db=db, payload=payload)
    await db.commit()
    await db.refresh(product)
    return ProductResponse.model_validate(product)


@router.get(
    "",
    response_model=PaginatedResponse[ProductResponse],
    summary="List products with pagination & search",
    description="Retrieves a paginated list of catalog products with optional keyword search and active filtering.",
)
async def list_products(
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
    search: Optional[str] = Query(default=None, description="Search term across name, SKU, and category"),
    is_active: Optional[bool] = Query(default=None, description="Filter by active status"),
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(get_current_active_admin),
) -> PaginatedResponse[ProductResponse]:
    items, total = await product_service.list_products(
        db=db,
        page=page,
        page_size=page_size,
        search=search,
        is_active=is_active,
    )
    pages = math.ceil(total / page_size) if total > 0 else 0
    return PaginatedResponse[ProductResponse](
        items=[ProductResponse.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@router.get(
    "/{product_id}",
    response_model=ProductResponse,
    summary="Get product details",
    description="Retrieves full metadata for a single product by UUID.",
)
async def get_product(
    product_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(get_current_active_admin),
) -> ProductResponse:
    product = await product_service.get_product(db=db, product_id=product_id)
    return ProductResponse.model_validate(product)


@router.put(
    "/{product_id}",
    response_model=ProductResponse,
    summary="Update product metadata",
    description="Updates existing product attributes (SKU, title, points, description). SKU uniqueness is re-verified.",
)
async def update_product(
    product_id: uuid.UUID,
    payload: ProductUpdate,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(get_current_active_admin),
) -> ProductResponse:
    product = await product_service.update_product(db=db, product_id=product_id, payload=payload)
    await db.commit()
    await db.refresh(product)
    return ProductResponse.model_validate(product)


@router.patch(
    "/{product_id}/status",
    response_model=ProductResponse,
    summary="Activate or deactivate product",
    description="Toggles the active state of a product. Inactive products cannot have new batches scheduled.",
)
async def update_product_status(
    product_id: uuid.UUID,
    payload: ProductStatusUpdate,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(get_current_active_admin),
) -> ProductResponse:
    product = await product_service.update_product_status(db=db, product_id=product_id, is_active=payload.is_active)
    await db.commit()
    await db.refresh(product)
    return ProductResponse.model_validate(product)
