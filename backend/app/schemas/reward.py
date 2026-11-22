"""Pydantic request and response schemas for Rewards."""

from datetime import datetime
from enum import Enum
from typing import Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field


class RewardStatus(str, Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"


class RewardBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, description="Reward name")
    description: Optional[str] = Field(default=None, max_length=2000, description="Detailed reward description")
    image_url: Optional[str] = Field(default=None, max_length=1000, description="Public image URL")
    points_required: int = Field(..., gt=0, le=1000000, description="Points required to redeem (greater than zero)")
    stock_quantity: int = Field(default=0, ge=0, description="Available stock quantity (non-negative)")


class RewardCreate(RewardBase):
    status: Optional[RewardStatus] = Field(default=RewardStatus.ACTIVE, description="Initial reward status")


class RewardUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = Field(default=None, max_length=2000)
    image_url: Optional[str] = Field(default=None, max_length=1000)
    points_required: Optional[int] = Field(default=None, gt=0, le=1000000)
    stock_quantity: Optional[int] = Field(default=None, ge=0)


class RewardStatusUpdate(BaseModel):
    status: RewardStatus


class RewardResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: Optional[str] = None
    image_url: Optional[str] = None
    points_required: int
    stock_quantity: int
    redeemed_count: int = 0
    status: RewardStatus
    created_at: datetime
    updated_at: datetime


class CustomerRewardResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: Optional[str] = None
    image_url: Optional[str] = None
    points_required: int
    stock_quantity: int
    created_at: datetime
