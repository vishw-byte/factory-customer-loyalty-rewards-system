from datetime import datetime, timezone
from enum import Enum
from typing import TYPE_CHECKING, List, Optional
import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum as SQLEnum,
    Integer,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.redemption import Redemption


class RewardType(str, Enum):
    PHYSICAL_GOOD = "PHYSICAL_GOOD"
    DIGITAL_VOUCHER = "DIGITAL_VOUCHER"


class Reward(Base):
    __tablename__ = "rewards"
    __table_args__ = (
        CheckConstraint("point_cost > 0", name="check_reward_point_cost_positive"),
        CheckConstraint("stock_quantity >= 0", name="check_reward_stock_non_negative"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    point_cost: Mapped[int] = mapped_column(Integer, nullable=False)
    stock_quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    reward_type: Mapped[RewardType] = mapped_column(
        SQLEnum(RewardType, native_enum=False), default=RewardType.PHYSICAL_GOOD, nullable=False
    )
    image_url: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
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
    redemptions: Mapped[List["Redemption"]] = relationship(
        "Redemption", back_populates="reward"
    )
