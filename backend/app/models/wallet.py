from datetime import datetime, timezone
from enum import Enum
from typing import TYPE_CHECKING, List, Optional
import uuid

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    Index,
    Integer,
    Text,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.user import User


class TransactionType(str, Enum):
    CREDIT = "CREDIT"
    DEBIT = "DEBIT"
    ADJUSTMENT = "ADJUSTMENT"
    REFUND = "REFUND"


class ReferenceType(str, Enum):
    PRODUCT_CODE = "PRODUCT_CODE"
    REDEMPTION = "REDEMPTION"
    ADMIN_ADJUSTMENT = "ADMIN_ADJUSTMENT"


class Wallet(Base):
    """Customer Wallet Ledger Header."""
    __tablename__ = "wallets"
    __table_args__ = (
        CheckConstraint("balance >= 0", name="check_wallet_balance_non_negative"),
        CheckConstraint("lifetime_earned >= 0", name="check_wallet_lifetime_earned_non_negative"),
        CheckConstraint("lifetime_redeemed >= 0", name="check_wallet_lifetime_redeemed_non_negative"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    customer_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    balance: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    lifetime_earned: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    lifetime_redeemed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    customer: Mapped["User"] = relationship("User", back_populates="wallet")
    transactions: Mapped[List["WalletTransaction"]] = relationship(
        "WalletTransaction",
        back_populates="wallet",
        cascade="all, delete-orphan",
        order_by="desc(WalletTransaction.created_at)",
    )


class WalletTransaction(Base):
    """
    Append-Only Immutable Transaction Ledger Row with Mathematical Invariant Verification.
    Strictly append-only; updates and deletions are forbidden.
    """
    __tablename__ = "wallet_transactions"
    __table_args__ = (
        CheckConstraint("balance_after >= 0", name="check_transaction_balance_after_non_negative"),
        CheckConstraint("amount != 0", name="check_transaction_amount_nonzero"),
        Index(
            "uq_single_refund_per_redemption",
            "reference_id",
            unique=True,
            postgresql_where=text("reference_type = 'REDEMPTION' AND transaction_type = 'REFUND'"),
            sqlite_where=text("reference_type = 'REDEMPTION' AND transaction_type = 'REFUND'"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    wallet_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("wallets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    amount: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="Positive for credits, negative for debits"
    )
    transaction_type: Mapped[TransactionType] = mapped_column(
        SQLEnum(TransactionType, native_enum=False), nullable=False, index=True
    )
    reference_type: Mapped[ReferenceType] = mapped_column(
        SQLEnum(ReferenceType, native_enum=False), nullable=False
    )
    reference_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), nullable=True, index=True
    )
    balance_after: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="Running balance snapshot after transaction"
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )

    # Relationships
    wallet: Mapped["Wallet"] = relationship("Wallet", back_populates="transactions")
