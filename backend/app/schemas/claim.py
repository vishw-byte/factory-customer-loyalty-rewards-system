"""Pydantic v2 schemas for customer product code claiming DTOs."""

from datetime import datetime
import uuid
from pydantic import BaseModel, Field


class CodeClaimRequest(BaseModel):
    """Payload for submitting a physical product code scratch-off or QR code scan."""

    product_code: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Plaintext 16-character Crockford Base32 product code (with or without hyphens)",
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "product_code": "K9B2-7R4W-N8M3-ZP5Q",
            }
        }
    }


class CodeClaimResponse(BaseModel):
    """Returned upon successful code redemption and wallet credit."""

    success: bool = True
    product_name: str
    batch_number: str
    points_earned: int
    updated_balance: int
    transaction_reference: uuid.UUID
    claimed_at: datetime
    message: str = "Code successfully redeemed! Points have been credited to your wallet."
