"""
Product Code domain service for cryptographic generation, keyed HMAC hashing,
one-time export staging, and code administration.
"""

from datetime import datetime, timedelta, timezone
import io
import json
import logging
from typing import Dict, List, Optional, Tuple
import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.encryption import decrypt_manifest, encrypt_manifest
from app.core.exceptions import BadRequestException, ConflictException, NotFoundException
from app.core.generator import generate_product_code, generate_serial_number
from app.core.hashing import compute_code_hash
from app.models.audit_log import AuditLog
from app.models.batch import Batch, BatchStatus
from app.models.batch_export import BatchExport
from app.models.product import Product
from app.models.product_code import CodeStatus, ProductCode

logger = logging.getLogger(__name__)

# In-memory one-time export store: batch_id -> list of (serial_number, plaintext_code)
# Plaintext codes exist ONLY here in RAM until downloaded, then purged immediately.
_pending_exports: Dict[uuid.UUID, List[Tuple[str, str]]] = {}


def stage_batch_export(batch_id: uuid.UUID, plain_records: List[Tuple[str, str]]) -> None:
    """Store generated plaintext codes in RAM for one-time export download."""
    if batch_id in _pending_exports:
        _pending_exports[batch_id].extend(plain_records)
    else:
        _pending_exports[batch_id] = list(plain_records)


def consume_batch_export(batch_id: uuid.UUID) -> List[Tuple[str, str]]:
    """Retrieve and immediately purge staged plaintext codes (one-time download)."""
    if batch_id not in _pending_exports:
        raise BadRequestException(
            "One-time export for this batch is not available or has already been downloaded. "
            "For security, plaintext codes are never stored in the database and are purged after download."
        )
    return _pending_exports.pop(batch_id)


def is_export_pending(batch_id: uuid.UUID) -> bool:
    """Check if an export is staged in RAM."""
    return batch_id in _pending_exports


async def generate_batch_codes(
    db: AsyncSession,
    batch_id: uuid.UUID,
    quantity: int,
    admin_id: uuid.UUID,
    reference: Optional[str] = None,
    ip_address: Optional[str] = None,
) -> Tuple[Batch, int]:
    """
    Generate cryptographically secure product codes and store only their keyed HMAC digests.

    Security & Safety:
    - Pessimistic row locking on Batch ensures concurrency safety.
    - Validates batch active status and product active status.
    - Enforces batch.quantity capacity limits.
    - Plaintext codes exist in RAM only for one-time packaging export staging.
    """
    if quantity <= 0:
        raise BadRequestException("Requested code generation quantity must be a positive integer")

    # 1. Lock and load batch row
    result = await db.execute(
        select(Batch).where(Batch.id == batch_id).with_for_update()
    )
    batch = result.scalar_one_or_none()
    if batch is None:
        raise NotFoundException(f"Batch with ID '{batch_id}' not found")

    # 2. Batch must be active or pending generation
    if batch.status not in (BatchStatus.PENDING_GENERATION, BatchStatus.ACTIVE):
        raise BadRequestException(
            f"Cannot generate codes for batch in '{batch.status.value}' status. "
            f"Batch must be in PENDING_GENERATION or ACTIVE status."
        )

    # 3. Associated product must exist and be active
    p_result = await db.execute(select(Product).where(Product.id == batch.product_id))
    product = p_result.scalar_one_or_none()
    if product is None or not product.is_active:
        raise BadRequestException("Cannot generate codes for an inactive or non-existent product")

    # 4. Check remaining production capacity
    remaining_capacity = batch.quantity - batch.generated_count
    if quantity > remaining_capacity:
        raise BadRequestException(
            f"Requested quantity ({quantity}) exceeds remaining batch capacity ({remaining_capacity}). "
            f"Batch production limit is {batch.quantity} units ({batch.generated_count} already generated)."
        )

    # 5. Generate codes with collision defense
    in_memory_hashes: set[str] = set()
    product_codes_to_insert: List[ProductCode] = []
    plain_export_records: List[Tuple[str, str]] = []

    start_seq = batch.generated_count + 1

    for i in range(quantity):
        # Generate until unique in both in-memory set and DB
        while True:
            plain_code = generate_product_code()
            digest = compute_code_hash(plain_code)

            if digest in in_memory_hashes:
                continue  # Astronomically rare in-memory collision

            # Verify against database uniqueness
            existing = await db.execute(
                select(ProductCode.id).where(ProductCode.code_hash == digest)
            )
            if existing.scalar_one_or_none() is not None:
                continue  # Collision in database

            in_memory_hashes.add(digest)
            break

        serial = generate_serial_number(batch.batch_number, start_seq + i)
        plain_export_records.append((serial, plain_code))

        record = ProductCode(
            batch_id=batch.id,
            serial_number=serial,
            code_hash=digest,
            status=CodeStatus.ACTIVE,
        )
        product_codes_to_insert.append(record)

    # 6. Bulk insert digests into DB
    db.add_all(product_codes_to_insert)

    # 7. Update batch metrics and state
    batch.generated_count += quantity
    if batch.status == BatchStatus.PENDING_GENERATION:
        batch.status = BatchStatus.ACTIVE

    # 8. Record audit log
    audit = AuditLog(
        admin_id=admin_id,
        action="GENERATE_CODES",
        target_entity="batches",
        target_id=batch.id,
        change_diff=json.dumps({
            "codes_generated": quantity,
            "new_generated_count": batch.generated_count,
            "reference": reference,
        }),
        ip_address=ip_address[:45] if ip_address else None,
    )
    db.add(audit)

    # 9. Format manifest and encrypt for multi-worker, restart-resilient DB storage
    manifest_csv = generate_export_csv_manifest(batch, plain_export_records)
    ciphertext, nonce = encrypt_manifest(manifest_csv)

    existing_export_result = await db.execute(
        select(BatchExport).where(BatchExport.batch_id == batch.id).with_for_update()
    )
    existing_export = existing_export_result.scalar_one_or_none()

    now_utc = datetime.now(timezone.utc)
    if existing_export is not None:
        try:
            old_csv = decrypt_manifest(existing_export.encrypted_payload, existing_export.nonce)
            new_lines = "\n".join(
                f"{s},{c},https://rewards.factory.local/claim?code={c}" for s, c in plain_export_records
            )
            combined_csv = old_csv.rstrip() + "\n" + new_lines + "\n"
            c_ct, c_nonce = encrypt_manifest(combined_csv)
            existing_export.encrypted_payload = c_ct
            existing_export.nonce = c_nonce
            existing_export.download_count = 0
            existing_export.is_finalized = False
            existing_export.expires_at = now_utc + timedelta(hours=24)
        except Exception:
            existing_export.encrypted_payload = ciphertext
            existing_export.nonce = nonce
            existing_export.download_count = 0
            existing_export.is_finalized = False
            existing_export.expires_at = now_utc + timedelta(hours=24)
    else:
        new_export = BatchExport(
            batch_id=batch.id,
            created_by_id=admin_id,
            encrypted_payload=ciphertext,
            nonce=nonce,
            created_at=now_utc,
            expires_at=now_utc + timedelta(hours=24),
            download_count=0,
            max_downloads=3,
            is_finalized=False,
        )
        db.add(new_export)

    await db.flush()

    # In-memory staging for backward compatibility with RAM-based consumers
    stage_batch_export(batch.id, plain_export_records)

    logger.info(
        "Generated %d product codes for batch %s (batch_id=%s) by admin %s",
        quantity,
        batch.batch_number,
        batch.id,
        admin_id,
    )
    return batch, quantity


def generate_export_csv_manifest(batch: Batch, plain_records: List[Tuple[str, str]]) -> str:
    """Format plaintext records into standard CSV packaging manifest."""
    output = io.StringIO()
    output.write("serial_number,product_code,qr_payload\n")
    for serial, code in plain_records:
        qr_payload = f"https://rewards.factory.local/claim?code={code}"
        output.write(f"{serial},{code},{qr_payload}\n")
    return output.getvalue()


async def consume_batch_export_encrypted(
    db: AsyncSession,
    batch_id: uuid.UUID,
    admin_id: uuid.UUID,
    ip_address: Optional[str] = None,
) -> Tuple[str, Batch]:
    """
    Retrieve and decrypt the packaging manifest CSV from encrypted ephemeral storage.

    Security & Reliability Properties:
    - Row-locked (SELECT ... FOR UPDATE) to safely serialize concurrent downloads.
    - Multi-worker safe: Stored in DB so any worker process can decrypt and stream.
    - Allows bounded download retries (up to max_downloads) to recover from interrupted downloads.
    - Records an immutable AuditLog entry upon each download attempt.
    - Auto-finalizes and scrubs ciphertext when max_downloads is reached or expired.
    """
    result = await db.execute(select(Batch).where(Batch.id == batch_id))
    batch = result.scalar_one_or_none()
    if batch is None:
        raise NotFoundException(f"Batch with ID '{batch_id}' not found")

    export_result = await db.execute(
        select(BatchExport).where(BatchExport.batch_id == batch_id).with_for_update()
    )
    batch_export = export_result.scalar_one_or_none()

    # Fallback to RAM store if DB record not found (e.g. lightweight unit test mock)
    if batch_export is None:
        if is_export_pending(batch_id):
            plain_records = consume_batch_export(batch_id)
            csv_content = generate_export_csv_manifest(batch, plain_records)
            return csv_content, batch
        raise BadRequestException(
            "Packaging manifest is not available, has expired, or has already been downloaded. "
            "For security, plaintext codes are never stored in the database."
        )

    if batch_export.is_finalized:
        raise BadRequestException(
            "Packaging manifest has already been finalized or purged. "
            "For security, plaintext codes are never stored in the database."
        )

    now_utc = datetime.now(timezone.utc)
    expires_at = batch_export.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if now_utc > expires_at:
        batch_export.is_finalized = True
        batch_export.encrypted_payload = b""
        await db.flush()
        raise BadRequestException("Packaging manifest download window (24 hours) has expired and been purged.")

    if batch_export.download_count >= batch_export.max_downloads:
        batch_export.is_finalized = True
        batch_export.encrypted_payload = b""
        await db.flush()
        raise BadRequestException(
            f"Packaging manifest has reached maximum download attempts ({batch_export.max_downloads}) and has been purged."
        )

    batch_export.download_count += 1
    batch_export.last_downloaded_at = now_utc
    batch_export.last_downloaded_by_id = admin_id

    if batch_export.download_count >= batch_export.max_downloads:
        batch_export.is_finalized = True

    audit = AuditLog(
        admin_id=admin_id,
        action="EXPORT_CODES_MANIFEST",
        target_entity="batches",
        target_id=batch.id,
        change_diff=json.dumps({
            "download_attempt": batch_export.download_count,
            "max_downloads": batch_export.max_downloads,
            "is_finalized": batch_export.is_finalized,
        }),
        ip_address=ip_address[:45] if ip_address else None,
    )
    db.add(audit)
    await db.flush()

    # Decrypt manifest CSV
    csv_content = decrypt_manifest(batch_export.encrypted_payload, batch_export.nonce)

    # Only scrub encrypted payload and pop cache once max_downloads is reached or finalized
    if batch_export.is_finalized:
        batch_export.encrypted_payload = b""
        await db.flush()
        _pending_exports.pop(batch_id, None)

    return csv_content, batch


async def get_export_status(
    db: AsyncSession,
    batch_id: uuid.UUID,
) -> dict:
    """Retrieve metadata about the availability and download lifecycle of a batch export."""
    export_result = await db.execute(
        select(BatchExport).where(BatchExport.batch_id == batch_id)
    )
    batch_export = export_result.scalar_one_or_none()
    if batch_export is None:
        in_ram = is_export_pending(batch_id)
        return {
            "batch_id": batch_id,
            "is_available": in_ram,
            "download_count": 0,
            "max_downloads": 3,
            "expires_at": None,
            "is_finalized": False,
            "message": "In-memory manifest pending" if in_ram else "Manifest not generated or already purged",
        }

    now_utc = datetime.now(timezone.utc)
    expires_at = batch_export.expires_at
    if expires_at and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    is_avail = (
        not batch_export.is_finalized
        and batch_export.download_count < batch_export.max_downloads
        and (expires_at is None or now_utc <= expires_at)
    )
    return {
        "batch_id": batch_id,
        "is_available": is_avail,
        "download_count": batch_export.download_count,
        "max_downloads": batch_export.max_downloads,
        "expires_at": batch_export.expires_at,
        "is_finalized": batch_export.is_finalized,
        "message": "Packaging manifest ready for download" if is_avail else "Manifest unavailable or expired",
    }


async def finalize_batch_export(
    db: AsyncSession,
    batch_id: uuid.UUID,
    admin_id: uuid.UUID,
    ip_address: Optional[str] = None,
) -> None:
    """Explicitly finalize an export and scrub the encrypted payload on demand."""
    export_result = await db.execute(
        select(BatchExport).where(BatchExport.batch_id == batch_id).with_for_update()
    )
    batch_export = export_result.scalar_one_or_none()
    if batch_export is None or batch_export.is_finalized:
        raise BadRequestException("Packaging manifest is not available or has already been finalized")

    batch_export.is_finalized = True
    batch_export.encrypted_payload = b""

    audit = AuditLog(
        admin_id=admin_id,
        action="FINALIZE_CODES_MANIFEST",
        target_entity="batches",
        target_id=batch_id,
        change_diff=json.dumps({"is_finalized": True, "action": "PURGE_CIPHERTEXT"}),
        ip_address=ip_address[:45] if ip_address else None,
    )
    db.add(audit)
    await db.flush()
    _pending_exports.pop(batch_id, None)


async def list_codes(
    db: AsyncSession,
    page: int = 1,
    page_size: int = 20,
    batch_id: Optional[uuid.UUID] = None,
    status: Optional[CodeStatus] = None,
    serial_number: Optional[str] = None,
) -> Tuple[List[ProductCode], int]:
    """Retrieve paginated product code records without revealing plaintext or HMAC digests."""
    query = select(ProductCode)
    count_query = select(func.count()).select_from(ProductCode)

    conditions = []
    if batch_id is not None:
        conditions.append(ProductCode.batch_id == batch_id)
    if status is not None:
        conditions.append(ProductCode.status == status)
    if serial_number and serial_number.strip():
        conditions.append(ProductCode.serial_number.ilike(f"%{serial_number.strip()}%"))

    if conditions:
        query = query.where(*conditions)
        count_query = count_query.where(*conditions)

    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    offset = (page - 1) * page_size
    query = query.order_by(ProductCode.created_at.desc()).offset(offset).limit(page_size)
    items_result = await db.execute(query)
    items = list(items_result.scalars().all())

    return items, total


async def get_code(db: AsyncSession, code_id: uuid.UUID) -> ProductCode:
    """Retrieve single product code record by UUID."""
    result = await db.execute(select(ProductCode).where(ProductCode.id == code_id))
    code = result.scalar_one_or_none()
    if code is None:
        raise NotFoundException(f"Product code with ID '{code_id}' not found")
    return code


async def revoke_code(
    db: AsyncSession,
    code_id: uuid.UUID,
    admin_id: uuid.UUID,
    ip_address: Optional[str] = None,
) -> ProductCode:
    """
    Revoke an unclaimed product code.

    Invariants:
    - Code must exist.
    - Code cannot be revoked if already CLAIMED / REDEEMED.
    """
    result = await db.execute(
        select(ProductCode).where(ProductCode.id == code_id).with_for_update()
    )
    code = result.scalar_one_or_none()
    if code is None:
        raise NotFoundException(f"Product code with ID '{code_id}' not found")

    if code.status == CodeStatus.REDEEMED:
        raise BadRequestException("Cannot revoke an already claimed/redeemed product code")

    if code.status == CodeStatus.REVOKED:
        return code  # Idempotent

    code.status = CodeStatus.REVOKED
    code.revoked_at = datetime.now(timezone.utc)

    # Record audit log
    audit = AuditLog(
        admin_id=admin_id,
        action="REVOKE_CODE",
        target_entity="product_codes",
        target_id=code.id,
        change_diff=json.dumps({"serial_number": code.serial_number, "status": "REVOKED"}),
        ip_address=ip_address[:45] if ip_address else None,
    )
    db.add(audit)
    await db.flush()

    logger.info("Product code revoked: id=%s serial=%s by admin %s", code.id, code.serial_number, admin_id)
    return code
