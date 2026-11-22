"""Pydantic request and response schemas for Redemptions."""

from datetime import datetime
from typing import Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field


class RewardRedeemRequest(BaseModel):
    shipping_address: Optional[str] = Field(
        default=None, max_length=1000, description="Optional physical shipping address or delivery instructions"
    )
    notes: Optional[str] = Field(
        default=None, max_length=500, description="Optional customer notes"
    )


class RedemptionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    success: bool = True
    redemption_id: uuid.UUID
    reward_id: uuid.UUID
    reward_name: str
    points_spent: int
    remaining_balance: int
    status: str
    transaction_id: uuid.UUID
    redeemed_at: datetime
    message: str
