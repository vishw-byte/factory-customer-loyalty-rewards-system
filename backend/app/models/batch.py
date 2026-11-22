from datetime import date, datetime, timezone
from enum import Enum
from typing import TYPE_CHECKING, List, Optional
import uuid

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    Integer,
    String,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.batch_export import BatchExport
    from app.models.product import Product
    from app.models.product_code import ProductCode


class BatchStatus(str, Enum):
    DRAFT = "DRAFT"
    PENDING_GENERATION = "PENDING_GENERATION"
    ACTIVE = "ACTIVE"
    EXPIRED = "EXPIRED"
    VOID = "VOID"


class Batch(Base):
    __tablename__ = "batches"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="check_batch_quantity_positive"),
        CheckConstraint("claimed_count >= 0", name="check_batch_claimed_count_non_negative"),
        CheckConstraint("generated_count >= 0", name="check_batch_generated_count_non_negative"),
        CheckConstraint("generated_count <= quantity", name="check_batch_generated_count_le_quantity"),
        CheckConstraint("points_override IS NULL OR points_override > 0", name="check_batch_points_override_positive"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    product_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("products.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    batch_number: Mapped[str] = mapped_column(
        String(100), unique=True, index=True, nullable=False
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    generated_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    claimed_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    points_override: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    status: Mapped[BatchStatus] = mapped_column(
        SQLEnum(BatchStatus, native_enum=False),
        default=BatchStatus.PENDING_GENERATION,
        nullable=False,
        index=True,
    )
    manufacturing_date: Mapped[date] = mapped_column(Date, nullable=False)
    expiry_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    product: Mapped["Product"] = relationship("Product", back_populates="batches")
    product_codes: Mapped[List["ProductCode"]] = relationship(
        "ProductCode", back_populates="batch", cascade="all, delete-orphan"
    )
    batch_export: Mapped[Optional["BatchExport"]] = relationship(
        "BatchExport", back_populates="batch", cascade="all, delete-orphan", uselist=False
    )
