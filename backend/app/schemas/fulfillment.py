"""Pydantic v2 schemas for fulfillment and order actions (Admin and Customer)."""

from datetime import datetime
from typing import Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.models.redemption import RedemptionStatus


class AdminRedemptionResponse(BaseModel):
    """Admin view of a redemption in list responses. Shipping address is omitted for privacy."""
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    customer_id: uuid.UUID
    customer_email: Optional[str] = None
    reward_id: uuid.UUID
    reward_name: str
    reward_type: str
    points_spent: int
    status: RedemptionStatus
    created_at: datetime
    updated_at: datetime
    shipped_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None
    cancelled_at: Optional[datetime] = None


class AdminRedemptionDetailResponse(AdminRedemptionResponse):
    """Detailed admin view including shipping address and customer name."""
    shipping_address: Optional[str] = None
    customer_name: Optional[str] = None
    idempotency_key: Optional[str] = None


class RedemptionStatusUpdate(BaseModel):
    """Admin request schema to transition fulfillment status."""
    status: RedemptionStatus = Field(..., description="Target status: SHIPPED, DELIVERED, or REJECTED")
    notes: Optional[str] = Field(default=None, max_length=500, description="Optional notes or rejection reason")


class CustomerRedemptionItem(BaseModel):
    """Customer view of an order in list responses. Shipping address is omitted in list view."""
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    reward_id: uuid.UUID
    reward_name: str
    reward_type: str
    points_spent: int
    status: RedemptionStatus
    created_at: datetime
    updated_at: datetime
    shipped_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None
    cancelled_at: Optional[datetime] = None


class CustomerRedemptionDetail(CustomerRedemptionItem):
    """Customer detailed view including the confirmed shipping address."""
    shipping_address: Optional[str] = None


class ShippingAddressUpdate(BaseModel):
    """Customer request schema to update shipping address while order is PENDING."""
    shipping_address: str = Field(
        ...,
        min_length=10,
        max_length=1000,
        description="Updated shipping address (minimum 10 non-whitespace characters)",
    )


class RedemptionCancelResponse(BaseModel):
    """Response returned upon successful customer cancellation and point refund."""
    success: bool = True
    redemption_id: uuid.UUID
    status: RedemptionStatus = RedemptionStatus.CANCELLED
    refunded_points: int
    new_balance: int
    message: str = "Redemption successfully cancelled and points refunded."
