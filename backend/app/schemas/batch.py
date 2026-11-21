"""Pydantic v2 schemas for Production Batch management DTOs."""

from datetime import date, datetime
from typing import Optional
import uuid
from pydantic import BaseModel, Field, field_validator, model_validator

from app.models.batch import BatchStatus
from app.schemas.product import ProductResponse


class BatchBase(BaseModel):
    """Base shared attributes for production batches."""

    product_id: uuid.UUID = Field(description="UUID of the associated product")
    batch_number: str = Field(min_length=1, max_length=100, description="Unique manufacturing batch identifier")
    quantity: int = Field(gt=0, description="Number of packaging units to produce")
    manufacturing_date: date = Field(description="Date of manufacturing production run")
    expiry_date: Optional[date] = Field(default=None, description="Optional product expiry date")
    points_override: Optional[int] = Field(default=None, ge=0, description="Optional point value overriding product default")
    status: BatchStatus = Field(default=BatchStatus.PENDING_GENERATION, description="Batch lifecycle status")

    @field_validator("batch_number")
    @classmethod
    def validate_batch_number(cls, v: str) -> str:
        cleaned = v.strip().upper()
        if not cleaned:
            raise ValueError("Batch number cannot be blank")
        return cleaned

    @field_validator("manufacturing_date")
    @classmethod
    def validate_mfg_date_not_future(cls, v: date) -> date:
        if v > date.today():
            raise ValueError("Manufacturing date cannot be in the future")
        return v

    @model_validator(mode="after")
    def validate_expiry_after_manufacturing(self) -> "BatchBase":
        if self.expiry_date is not None:
            if self.expiry_date <= self.manufacturing_date:
                raise ValueError("Expiry date must be later than manufacturing date")
        return self


class BatchCreate(BatchBase):
    """Payload for creating a new production batch."""

    model_config = {
        "json_schema_extra": {
            "example": {
                "product_id": "00000000-0000-0000-0000-000000000000",
                "batch_number": "BATCH-2026-DRL-001",
                "quantity": 5000,
                "manufacturing_date": "2026-11-20",
                "expiry_date": "2028-11-20",
                "points_override": None,
                "status": "PENDING_GENERATION",
            }
        }
    }


class BatchUpdate(BaseModel):
    """Payload for updating an existing production batch."""

    batch_number: Optional[str] = Field(default=None, min_length=1, max_length=100)
    manufacturing_date: Optional[date] = None
    expiry_date: Optional[date] = None
    quantity: Optional[int] = Field(default=None, gt=0)
    points_override: Optional[int] = Field(default=None, ge=0)

    @field_validator("batch_number")
    @classmethod
    def validate_batch_number(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            cleaned = v.strip().upper()
            if not cleaned:
                raise ValueError("Batch number cannot be blank")
            return cleaned
        return v

    @field_validator("manufacturing_date")
    @classmethod
    def validate_mfg_date(cls, v: Optional[date]) -> Optional[date]:
        if v is not None and v > date.today():
            raise ValueError("Manufacturing date cannot be in the future")
        return v

    @model_validator(mode="after")
    def validate_dates(self) -> "BatchUpdate":
        if self.manufacturing_date and self.expiry_date:
            if self.expiry_date <= self.manufacturing_date:
                raise ValueError("Expiry date must be later than manufacturing date")
        return self


class BatchStatusUpdate(BaseModel):
    """Payload for changing the lifecycle state of a batch."""

    status: BatchStatus = Field(description="Target lifecycle status")


class BatchResponse(BaseModel):
    """Response DTO for batch details."""

    id: uuid.UUID
    product_id: uuid.UUID
    batch_number: str
    quantity: int
    generated_count: int
    claimed_count: int
    points_override: Optional[int]
    status: BatchStatus
    manufacturing_date: date
    expiry_date: Optional[date]
    created_at: datetime
    updated_at: datetime
    product: Optional[ProductResponse] = None

    model_config = {"from_attributes": True}
