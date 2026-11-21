from datetime import datetime, timezone
from typing import TYPE_CHECKING, Optional
import uuid

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.batch import Batch
    from app.models.user import User


class BatchExport(Base):
    """
    Ephemeral encrypted storage for packaging code manifests.

    Security & Reliability Properties:
    - Zero permanent plaintext: The manifest CSV is encrypted using AES-256-GCM.
    - Multi-worker safe: Stored in DB so any FastAPI worker process can serve downloads.
    - Resilient to network disconnects: Allows up to max_downloads (default 3) within expires_at TTL.
    - Once downloaded max times, expired, or explicitly finalized, the payload is purged.
    """

    __tablename__ = "batch_exports"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    batch_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("batches.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    created_by_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    encrypted_payload: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    nonce: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    download_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_downloads: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    last_downloaded_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_downloaded_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    is_finalized: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Relationships
    batch: Mapped["Batch"] = relationship("Batch", back_populates="batch_export")
    created_by: Mapped["User"] = relationship("User", foreign_keys=[created_by_id])
    last_downloaded_by: Mapped[Optional["User"]] = relationship(
        "User", foreign_keys=[last_downloaded_by_id]
    )
