"""Product domain service for administrative product catalog management."""

import logging
from typing import Optional, Tuple
import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictException, NotFoundException
from app.models.product import Product
from app.schemas.product import ProductCreate, ProductUpdate

logger = logging.getLogger(__name__)


async def create_product(db: AsyncSession, payload: ProductCreate) -> Product:
    """Create a new product in the factory catalog."""
    # Check for duplicate SKU
    result = await db.execute(select(Product).where(Product.sku == payload.sku))
    if result.scalar_one_or_none() is not None:
        raise ConflictException(f"Product with SKU '{payload.sku}' already exists")

    product = Product(
        name=payload.name,
        sku=payload.sku,
        description=payload.description,
        category=payload.category,
        default_points=payload.default_points,
        packaging_type=payload.packaging_type,
        image_url=payload.image_url,
        is_active=payload.is_active,
    )
    db.add(product)
    await db.flush()
    logger.info("Product created: id=%s sku=%s name=%s", product.id, product.sku, product.name)
    return product


async def get_product(db: AsyncSession, product_id: uuid.UUID) -> Product:
    """Retrieve product by its unique UUID."""
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()
    if product is None:
        raise NotFoundException(f"Product with ID '{product_id}' not found")
    return product


async def list_products(
    db: AsyncSession,
    page: int = 1,
    page_size: int = 20,
    search: Optional[str] = None,
    is_active: Optional[bool] = None,
) -> Tuple[list[Product], int]:
    """List products with pagination, search, and active status filtering."""
    query = select(Product)
    count_query = select(func.count()).select_from(Product)

    conditions = []
    if search and search.strip():
        term = f"%{search.strip()}%"
        conditions.append(
            or_(
                Product.name.ilike(term),
                Product.sku.ilike(term),
                Product.category.ilike(term),
            )
        )
    if is_active is not None:
        conditions.append(Product.is_active == is_active)

    if conditions:
        query = query.where(*conditions)
        count_query = count_query.where(*conditions)

    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    offset = (page - 1) * page_size
    query = query.order_by(Product.created_at.desc()).offset(offset).limit(page_size)
    items_result = await db.execute(query)
    items = list(items_result.scalars().all())

    return items, total


async def update_product(
    db: AsyncSession,
    product_id: uuid.UUID,
    payload: ProductUpdate,
) -> Product:
    """Update an existing product's metadata."""
    product = await get_product(db, product_id)

    # Check for SKU conflict if updating SKU
    if payload.sku is not None and payload.sku != product.sku:
        existing = await db.execute(
            select(Product).where(Product.sku == payload.sku, Product.id != product_id)
        )
        if existing.scalar_one_or_none() is not None:
            raise ConflictException(f"Product with SKU '{payload.sku}' already exists")
        product.sku = payload.sku

    if payload.name is not None:
        product.name = payload.name
    if payload.description is not None:
        product.description = payload.description
    if payload.category is not None:
        product.category = payload.category
    if payload.default_points is not None:
        product.default_points = payload.default_points
    if payload.packaging_type is not None:
        product.packaging_type = payload.packaging_type
    if payload.image_url is not None:
        product.image_url = payload.image_url
    if payload.is_active is not None:
        product.is_active = payload.is_active

    await db.flush()
    logger.info("Product updated: id=%s sku=%s", product.id, product.sku)
    return product


async def update_product_status(
    db: AsyncSession,
    product_id: uuid.UUID,
    is_active: bool,
) -> Product:
    """Activate or deactivate a product."""
    product = await get_product(db, product_id)
    product.is_active = is_active
    await db.flush()
    logger.info("Product status updated: id=%s is_active=%s", product.id, is_active)
    return product
