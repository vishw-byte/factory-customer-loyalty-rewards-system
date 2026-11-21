"""Pydantic v2 schemas for common shared structures (pagination, error envelope)."""

from typing import Generic, List, Optional, TypeVar
from pydantic import BaseModel

T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    """Generic paginated response wrapper."""

    items: List[T]
    total: int
    page: int
    page_size: int
    pages: int


class ErrorResponse(BaseModel):
    """Standard JSON error envelope returned by exception handlers."""

    detail: str
    code: Optional[str] = None
