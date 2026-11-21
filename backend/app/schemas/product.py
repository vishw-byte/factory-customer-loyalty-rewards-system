"""Pydantic v2 schemas for Product management DTOs."""

from datetime import datetime
from typing import Optional
import uuid
from pydantic import BaseModel, Field, field_validator


class ProductBase(BaseModel):
    """Base shared attributes for products."""

    name: str = Field(min_length=1, max_length=255, description="Product title / name")
    sku: str = Field(min_length=1, max_length=100, description="Stock Keeping Unit (unique)")
    description: Optional[str] = Field(default=None, description="Detailed product description")
    category: str = Field(default="General", min_length=1, max_length=100, description="Product category")
    default_points: int = Field(ge=0, description="Points earned per valid product code")
    packaging_type: str = Field(default="Box", min_length=1, max_length=100, description="Packaging packaging type")
    image_url: Optional[str] = Field(default=None, max_length=500, description="Optional product image URL")
    is_active: bool = Field(default=True, description="Whether product is active")

    @field_validator("name")
    @classmethod
    def validate_name_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Product name cannot be empty or whitespace only")
        return v.strip()

    @field_validator("sku")
    @classmethod
    def validate_sku_format(cls, v: str) -> str:
        cleaned = v.strip().upper()
        if not cleaned:
            raise ValueError("SKU cannot be empty or whitespace only")
        return cleaned


class ProductCreate(ProductBase):
    """Payload for creating a new product."""

    model_config = {
        "json_schema_extra": {
            "example": {
                "name": "Heavy Duty Cordless Drill 20V",
                "sku": "DRL-20V-001",
                "description": "Industrial grade brushless cordless drill with battery pack.",
                "category": "Power Tools",
                "default_points": 100,
                "packaging_type": "Rigid Box",
                "image_url": "https://cdn.factoryrewards.local/products/drl-20v.png",
                "is_active": True,
            }
        }
    }


class ProductUpdate(BaseModel):
    """Payload for updating an existing product (all fields optional)."""

    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    sku: Optional[str] = Field(default=None, min_length=1, max_length=100)
    description: Optional[str] = None
    category: Optional[str] = Field(default=None, min_length=1, max_length=100)
    default_points: Optional[int] = Field(default=None, ge=0)
    packaging_type: Optional[str] = Field(default=None, min_length=1, max_length=100)
    image_url: Optional[str] = Field(default=None, max_length=500)
    is_active: Optional[bool] = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            if not v.strip():
                raise ValueError("Product name cannot be blank")
            return v.strip()
        return v

    @field_validator("sku")
    @classmethod
    def validate_sku(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            cleaned = v.strip().upper()
            if not cleaned:
                raise ValueError("SKU cannot be blank")
            return cleaned
        return v


class ProductStatusUpdate(BaseModel):
    """Payload for activating or deactivating a product."""

    is_active: bool = Field(description="Target active state")


class ProductResponse(ProductBase):
    """Response DTO for product details."""

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
