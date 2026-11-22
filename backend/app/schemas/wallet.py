"""Pydantic v2 schemas for customer wallet and transaction ledger DTOs."""

from datetime import datetime
from typing import List, Optional
import uuid
from pydantic import BaseModel, Field

from app.models.wallet import ReferenceType, TransactionType


class WalletResponse(BaseModel):
    """Customer wallet summary."""

    id: uuid.UUID
    customer_id: uuid.UUID
    balance: int
    lifetime_earned: int
    lifetime_redeemed: int
    updated_at: datetime

    model_config = {"from_attributes": True}


class WalletTransactionResponse(BaseModel):
    """Immutable ledger record representing a single balance change event."""

    id: uuid.UUID
    wallet_id: uuid.UUID
    amount: int
    transaction_type: TransactionType
    reference_type: ReferenceType
    reference_id: Optional[uuid.UUID] = None
    balance_after: int
    notes: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class PaginatedWalletTransactionsResponse(BaseModel):
    """Paginated list of wallet transaction ledger records."""

    items: List[WalletTransactionResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
