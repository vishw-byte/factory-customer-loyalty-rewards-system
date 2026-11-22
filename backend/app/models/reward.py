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


class RewardStatus(str, Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"


class RewardType(str, Enum):
    PHYSICAL_GOOD = "PHYSICAL_GOOD"
    DIGITAL_VOUCHER = "DIGITAL_VOUCHER"


class Reward(Base):
    __tablename__ = "rewards"
    __table_args__ = (
        CheckConstraint("points_required > 0", name="check_reward_points_required_positive"),
        CheckConstraint("stock_quantity >= 0", name="check_reward_stock_non_negative"),
        CheckConstraint("redeemed_count >= 0", name="check_reward_redeemed_count_non_negative"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(100), default="General", index=True, nullable=False)
    points_required: Mapped[int] = mapped_column(Integer, nullable=False)
    stock_quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    redeemed_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    reward_type: Mapped[RewardType] = mapped_column(
        SQLEnum(RewardType, native_enum=False), default=RewardType.PHYSICAL_GOOD, nullable=False
    )
    image_url: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    status: Mapped[RewardStatus] = mapped_column(
        SQLEnum(RewardStatus, native_enum=False), default=RewardStatus.ACTIVE, nullable=False, index=True
    )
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

    # Backward compatibility properties for tests that used title, point_cost, or is_active directly
    def __init__(self, *args, **kwargs):
        if "title" in kwargs and "name" not in kwargs:
            kwargs["name"] = kwargs.pop("title")
        if "point_cost" in kwargs and "points_required" not in kwargs:
            kwargs["points_required"] = kwargs.pop("point_cost")
        if "status" in kwargs and "is_active" not in kwargs:
            kwargs["is_active"] = (kwargs["status"] == RewardStatus.ACTIVE)
        elif "is_active" in kwargs and "status" not in kwargs:
            kwargs["status"] = RewardStatus.ACTIVE if kwargs["is_active"] else RewardStatus.INACTIVE
        super().__init__(*args, **kwargs)

    @property
    def title(self) -> str:
        return self.name

    @title.setter
    def title(self, value: str):
        self.name = value

    @property
    def point_cost(self) -> int:
        return self.points_required

    @point_cost.setter
    def point_cost(self, value: int):
        self.points_required = value

    # Relationships
    redemptions: Mapped[List["Redemption"]] = relationship(
        "Redemption", back_populates="reward"
    )
