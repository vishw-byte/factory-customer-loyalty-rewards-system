"""Pydantic v2 schemas for Product Code management DTOs."""

from datetime import datetime
from typing import Optional
import uuid
from pydantic import BaseModel, Field

from app.models.product_code import CodeStatus


class CodeGenerateRequest(BaseModel):
    """Payload for requesting product code generation on a batch."""

    quantity: int = Field(gt=0, le=50000, description="Number of unique codes to generate (positive integer)")
    reference: Optional[str] = Field(
        default=None,
        max_length=255,
        description="Optional administrative reference or job description",
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "quantity": 1000,
                "reference": "Initial manufacturing run print manifest #1",
            }
        }
    }


class CodeGenerateResponse(BaseModel):
    """Returned upon successful code generation."""

    batch_id: uuid.UUID
    batch_number: str
    codes_generated: int
    total_batch_generated: int
    remaining_batch_capacity: int
    message: str = "Codes successfully generated and indexed. One-time export is ready."


class CodeResponse(BaseModel):
    """
    Public administrative representation of a product code record.
    CRITICAL: Plaintext code and raw HMAC digest are NEVER exposed in this DTO.
    """

    id: uuid.UUID
    batch_id: uuid.UUID
    serial_number: str
    status: CodeStatus
    created_at: datetime
    redeemed_at: Optional[datetime] = None
    revoked_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class CodeRevokeResponse(BaseModel):
    """Returned upon successful code revocation."""

    id: uuid.UUID
    serial_number: str
    status: CodeStatus
    revoked_at: datetime
    message: str = "Product code successfully revoked"


class ExportStatusResponse(BaseModel):
    """Status metadata for batch packaging manifest export."""

    batch_id: uuid.UUID
    is_available: bool
    download_count: int
    max_downloads: int
    expires_at: Optional[datetime] = None
    is_finalized: bool
    message: str


class ExportFinalizeResponse(BaseModel):
    """Confirmation when an administrator explicitly finalizes/burns a manifest."""

    batch_id: uuid.UUID
    is_finalized: bool
    message: str = "Packaging manifest successfully finalized and encrypted payload purged."
