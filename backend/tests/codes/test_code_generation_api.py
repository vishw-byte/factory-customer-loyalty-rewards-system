"""
Integration tests for Secure Product Code Generation, HMAC Hashing,
One-Time Manifest Export, and Administrative Code Lifecycle Management.
"""

from datetime import date, timedelta
import uuid
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.hashing import compute_code_hash, verify_code_hash
from app.models.batch import Batch, BatchStatus
from app.models.product import Product
from app.models.product_code import CodeStatus, ProductCode

BASE_BATCHES_URL = "/api/v1/admin/batches"
BASE_CODES_URL = "/api/v1/admin/codes"


# ---------------------------------------------------------------------------
# 1. Code Generation Tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_admin_generate_codes_success(
    client: AsyncClient, admin_headers: dict[str, str], active_batch: Batch, db_session: AsyncSession
):
    """Admin can generate 50 cryptographically secure codes for an active batch."""
    payload = {"quantity": 50, "reference": "Run #1 packaging test"}
    resp = await client.post(
        f"{BASE_BATCHES_URL}/{active_batch.id}/generate-codes",
        json=payload,
        headers=admin_headers,
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["codes_generated"] == 50
    assert data["total_batch_generated"] == 50
    assert data["remaining_batch_capacity"] == 4950
    assert data["batch_number"] == active_batch.batch_number

    # Verify database state
    codes_result = await db_session.execute(
        select(ProductCode).where(ProductCode.batch_id == active_batch.id)
    )
    codes = list(codes_result.scalars().all())
    assert len(codes) == 50

    # Verify each code has an HMAC digest (64 chars hex) and sequential serial number
    for c in codes:
        assert len(c.code_hash) == 64
        assert c.status == CodeStatus.ACTIVE
        assert c.serial_number.startswith(f"SN-{active_batch.batch_number}-")


@pytest.mark.asyncio
async def test_admin_generate_codes_invalid_quantity(
    client: AsyncClient, admin_headers: dict[str, str], active_batch: Batch
):
    """Quantity <= 0 is rejected with HTTP 422 Unprocessable Entity."""
    for invalid_qty in (0, -10):
        resp = await client.post(
            f"{BASE_BATCHES_URL}/{active_batch.id}/generate-codes",
            json={"quantity": invalid_qty},
            headers=admin_headers,
        )
        assert resp.status_code == 422


@pytest.mark.asyncio
async def test_admin_generate_codes_inactive_batch_rejection(
    client: AsyncClient, admin_headers: dict[str, str], active_product: Product, db_session: AsyncSession
):
    """Batches in DRAFT, EXPIRED, or VOID status reject code generation (HTTP 400)."""
    for bad_status in (BatchStatus.DRAFT, BatchStatus.EXPIRED, BatchStatus.VOID):
        batch = Batch(
            product_id=active_product.id,
            batch_number=f"BATCH-INACT-{bad_status.value}",
            quantity=1000,
            status=bad_status,
            manufacturing_date=date.today(),
        )
        db_session.add(batch)
        await db_session.commit()
        await db_session.refresh(batch)

        resp = await client.post(
            f"{BASE_BATCHES_URL}/{batch.id}/generate-codes",
            json={"quantity": 100},
            headers=admin_headers,
        )
        assert resp.status_code == 400
        assert "cannot generate codes" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_admin_generate_codes_inactive_product_rejection(
    client: AsyncClient, admin_headers: dict[str, str], inactive_product: Product, db_session: AsyncSession
):
    """Batches belonging to an inactive product reject code generation (HTTP 400)."""
    batch = Batch(
        product_id=inactive_product.id,
        batch_number="BATCH-INACTIVE-PARENT",
        quantity=500,
        status=BatchStatus.PENDING_GENERATION,
        manufacturing_date=date.today(),
    )
    db_session.add(batch)
    await db_session.commit()
    await db_session.refresh(batch)

    resp = await client.post(
        f"{BASE_BATCHES_URL}/{batch.id}/generate-codes",
        json={"quantity": 50},
        headers=admin_headers,
    )
    assert resp.status_code == 400
    assert "inactive" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_admin_generate_codes_production_quantity_limit(
    client: AsyncClient, admin_headers: dict[str, str], active_batch: Batch
):
    """Requesting more codes than the remaining batch capacity returns HTTP 400 Bad Request."""
    # Batch quantity is 5,000. Request 5,001.
    resp = await client.post(
        f"{BASE_BATCHES_URL}/{active_batch.id}/generate-codes",
        json={"quantity": 5001},
        headers=admin_headers,
    )
    assert resp.status_code == 400
    assert "exceeds remaining batch capacity" in resp.json()["detail"].lower()


# ---------------------------------------------------------------------------
# 2. Database Cryptographic Invariant Tests (Zero Plaintext Persistence)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_plaintext_never_stored_in_database(
    client: AsyncClient, admin_headers: dict[str, str], active_batch: Batch, db_session: AsyncSession
):
    """
    CRITICAL SECURITY ASSERTION:
    Inspect database records to prove raw plaintext codes are NEVER stored.
    Only 64-character keyed HMAC-SHA256 digests exist.
    """
    await client.post(
        f"{BASE_BATCHES_URL}/{active_batch.id}/generate-codes",
        json={"quantity": 20},
        headers=admin_headers,
    )

    # Direct raw database query
    result = await db_session.execute(
        select(ProductCode).where(ProductCode.batch_id == active_batch.id)
    )
    records = list(result.scalars().all())
    assert len(records) == 20

    for r in records:
        # 1. code_hash is exactly 64 hex characters (256-bit digest)
        assert len(r.code_hash) == 64
        assert all(c in "0123456789abcdef" for c in r.code_hash)
        # 2. Assert no column or attribute holds a plaintext code string
        assert not hasattr(r, "code")
        assert not hasattr(r, "plaintext")
        assert not hasattr(r, "plain_code")


@pytest.mark.asyncio
async def test_hmac_digest_lookup_and_verification(
    client: AsyncClient, admin_headers: dict[str, str], active_batch: Batch, db_session: AsyncSession
):
    """
    Verify that exported plaintext codes verify cleanly against the database HMAC digests.
    """
    # 1. Generate codes
    await client.post(
        f"{BASE_BATCHES_URL}/{active_batch.id}/generate-codes",
        json={"quantity": 5},
        headers=admin_headers,
    )

    # 2. Export plaintext codes
    export_resp = await client.get(
        f"{BASE_BATCHES_URL}/{active_batch.id}/codes/export",
        headers=admin_headers,
    )
    assert export_resp.status_code == 200
    lines = export_resp.text.strip().split("\n")[1:]  # Skip header

    # 3. For each exported plaintext code, assert compute_code_hash matches DB record
    for line in lines:
        serial, plain_code, _qr = line.split(",")
        db_record_result = await db_session.execute(
            select(ProductCode).where(ProductCode.serial_number == serial)
        )
        db_code = db_record_result.scalar_one()

        # Computed digest of exported plain code matches database hash
        assert compute_code_hash(plain_code) == db_code.code_hash
        assert verify_code_hash(plain_code, db_code.code_hash) is True


# ---------------------------------------------------------------------------
# 3. Secure One-Time Export Tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_secure_one_time_export_consumed_after_first_download(
    client: AsyncClient, admin_headers: dict[str, str], active_batch: Batch
):
    """
    Export is one-time only.
    First call succeeds (200 OK with CSV).
    Second call returns HTTP 400 Bad Request because plaintext memory is purged.
    """
    # Generate
    await client.post(
        f"{BASE_BATCHES_URL}/{active_batch.id}/generate-codes",
        json={"quantity": 10},
        headers=admin_headers,
    )

    # First download (succeeds)
    resp1 = await client.get(
        f"{BASE_BATCHES_URL}/{active_batch.id}/codes/export",
        headers=admin_headers,
    )
    assert resp1.status_code == 200
    assert "text/csv" in resp1.headers["content-type"]
    assert "serial_number,product_code,qr_payload" in resp1.text
    rows = resp1.text.strip().split("\n")
    assert len(rows) == 11  # Header + 10 codes

    # Second download (must be rejected as plaintext has been purged)
    resp2 = await client.get(
        f"{BASE_BATCHES_URL}/{active_batch.id}/codes/export",
        headers=admin_headers,
    )
    assert resp2.status_code == 400
    assert "already been downloaded" in resp2.json()["detail"].lower()


@pytest.mark.asyncio
async def test_export_without_generation_rejected(
    client: AsyncClient, admin_headers: dict[str, str], active_batch: Batch
):
    """Calling export on a batch that has no staged codes returns HTTP 400 Bad Request."""
    resp = await client.get(
        f"{BASE_BATCHES_URL}/{active_batch.id}/codes/export",
        headers=admin_headers,
    )
    assert resp.status_code == 400


# ---------------------------------------------------------------------------
# 4. Code Listing & Administrative Status Inspection Tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_admin_list_codes_pagination_and_masking(
    client: AsyncClient, admin_headers: dict[str, str], active_batch: Batch
):
    """
    Admin can list codes for a batch.
    Assert response contains serial numbers and status, but NO plain codes or HMAC hashes.
    """
    await client.post(
        f"{BASE_BATCHES_URL}/{active_batch.id}/generate-codes",
        json={"quantity": 15},
        headers=admin_headers,
    )

    resp = await client.get(
        f"{BASE_BATCHES_URL}/{active_batch.id}/codes?page=1&page_size=10",
        headers=admin_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 15
    assert len(data["items"]) == 10

    # Ensure no plaintext or raw hash is leaked in the item list
    for item in data["items"]:
        assert "serial_number" in item
        assert "status" in item
        assert item["status"] == "ACTIVE"
        assert "product_code" not in item
        assert "code_hash" not in item
        assert "plaintext" not in item


@pytest.mark.asyncio
async def test_admin_get_code_details(
    client: AsyncClient, admin_headers: dict[str, str], active_batch: Batch, db_session: AsyncSession
):
    """Admin can inspect individual code status by UUID."""
    await client.post(
        f"{BASE_BATCHES_URL}/{active_batch.id}/generate-codes",
        json={"quantity": 1},
        headers=admin_headers,
    )
    res = await db_session.execute(
        select(ProductCode).where(ProductCode.batch_id == active_batch.id)
    )
    code = res.scalar_one()

    resp = await client.get(f"{BASE_CODES_URL}/{code.id}", headers=admin_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["id"] == str(code.id)
    assert data["serial_number"] == code.serial_number
    assert data["status"] == "ACTIVE"


# ---------------------------------------------------------------------------
# 5. Code Revocation Tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_admin_revoke_unclaimed_code(
    client: AsyncClient, admin_headers: dict[str, str], active_batch: Batch, db_session: AsyncSession
):
    """Admin can revoke an unclaimed ACTIVE code."""
    await client.post(
        f"{BASE_BATCHES_URL}/{active_batch.id}/generate-codes",
        json={"quantity": 1},
        headers=admin_headers,
    )
    res = await db_session.execute(
        select(ProductCode).where(ProductCode.batch_id == active_batch.id)
    )
    code = res.scalar_one()

    resp = await client.patch(f"{BASE_CODES_URL}/{code.id}/revoke", headers=admin_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "REVOKED"
    assert data["revoked_at"] is not None

    # Verify database state
    await db_session.refresh(code)
    assert code.status == CodeStatus.REVOKED
    assert code.revoked_at is not None


@pytest.mark.asyncio
async def test_admin_revoke_claimed_code_rejected(
    client: AsyncClient, admin_headers: dict[str, str], active_batch: Batch, db_session: AsyncSession
):
    """Claimed (REDEEMED) codes cannot be revoked (HTTP 400 Bad Request)."""
    await client.post(
        f"{BASE_BATCHES_URL}/{active_batch.id}/generate-codes",
        json={"quantity": 1},
        headers=admin_headers,
    )
    res = await db_session.execute(
        select(ProductCode).where(ProductCode.batch_id == active_batch.id)
    )
    code = res.scalar_one()
    # Mark code as REDEEMED (simulating claimed by customer)
    code.status = CodeStatus.REDEEMED
    await db_session.commit()

    resp = await client.patch(f"{BASE_CODES_URL}/{code.id}/revoke", headers=admin_headers)
    assert resp.status_code == 400
    assert "already claimed" in resp.json()["detail"].lower()


# ---------------------------------------------------------------------------
# 6. RBAC & Access Control Tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_customer_denied_code_generation_and_export(
    client: AsyncClient, customer_headers: dict[str, str], active_batch: Batch
):
    """Customer accounts receive HTTP 403 Forbidden on code generation and export."""
    # Generate
    resp_gen = await client.post(
        f"{BASE_BATCHES_URL}/{active_batch.id}/generate-codes",
        json={"quantity": 10},
        headers=customer_headers,
    )
    assert resp_gen.status_code == 403

    # Export
    resp_exp = await client.get(
        f"{BASE_BATCHES_URL}/{active_batch.id}/codes/export",
        headers=customer_headers,
    )
    assert resp_exp.status_code == 403

    # Revoke
    resp_rev = await client.patch(
        f"{BASE_CODES_URL}/{uuid.uuid4()}/revoke",
        headers=customer_headers,
    )
    assert resp_rev.status_code == 403


@pytest.mark.asyncio
async def test_unauthenticated_denied_code_operations(
    client: AsyncClient, active_batch: Batch
):
    """Unauthenticated requests receive HTTP 401 Unauthorized."""
    resp = await client.post(
        f"{BASE_BATCHES_URL}/{active_batch.id}/generate-codes",
        json={"quantity": 10},
    )
    assert resp.status_code == 401
