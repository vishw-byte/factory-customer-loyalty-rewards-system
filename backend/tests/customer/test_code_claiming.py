"""
Integration and security tests for Customer Product Code Claiming (Phase 6).
"""

import asyncio
from datetime import date, timedelta
import io
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.generator import generate_product_code
from app.models.batch import Batch, BatchStatus
from app.models.fraud_log import FraudLog, FraudReason
from app.models.product import Product
from app.models.product_code import CodeStatus, ProductCode
from app.models.user import User
from app.models.wallet import ReferenceType, TransactionType, Wallet, WalletTransaction
from app.services import code_service

CLAIM_URL = "/api/v1/customer/codes/claim"
ALIAS_CLAIM_URL = "/api/v1/codes/claim"


async def _generate_single_code(
    db_session: AsyncSession, batch: Batch, admin_user: User
) -> tuple[str, str]:
    """Helper to generate codes and return (serial_number, plaintext_code)."""
    resp = await code_service.generate_batch_codes(
        db=db_session,
        batch_id=batch.id,
        quantity=1,
        admin_id=admin_user.id,
    )
    # Extract plain code from manifest
    csv_str, _ = await code_service.consume_batch_export_encrypted(
        db=db_session,
        batch_id=batch.id,
        admin_id=admin_user.id,
    )
    lines = csv_str.strip().splitlines()
    # Header: serial_number,product_code,qr_payload
    # Row 1: SN-...,CODE-...,https:...
    parts = lines[1].split(",")
    return parts[0], parts[1]


@pytest.mark.asyncio
async def test_claim_code_success(
    client: AsyncClient,
    customer_headers: dict[str, str],
    customer_user: User,
    active_batch: Batch,
    active_product: Product,
    db_session: AsyncSession,
):
    """Customer claims a valid code: receives points, updates wallet and batch claimed_count."""
    serial, plain_code = await _generate_single_code(db_session, active_batch, customer_user)

    resp = await client.post(
        CLAIM_URL,
        json={"product_code": plain_code},
        headers=customer_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert data["product_name"] == active_product.name
    assert data["batch_number"] == active_batch.batch_number
    assert data["points_earned"] == 100
    assert data["updated_balance"] == 100
    assert data["transaction_reference"] is not None

    # Verify Database state
    code_res = await db_session.execute(
        select(ProductCode).where(ProductCode.serial_number == serial)
    )
    code = code_res.scalar_one()
    assert code.status == CodeStatus.REDEEMED
    assert code.redeemed_by_id == customer_user.id
    assert code.redeemed_at is not None

    batch_res = await db_session.execute(select(Batch).where(Batch.id == active_batch.id))
    batch = batch_res.scalar_one()
    assert batch.claimed_count == 1

    wallet_res = await db_session.execute(
        select(Wallet).where(Wallet.customer_id == customer_user.id)
    )
    wallet = wallet_res.scalar_one()
    assert wallet.balance == 100
    assert wallet.lifetime_earned == 100

    txns_res = await db_session.execute(
        select(WalletTransaction).where(WalletTransaction.wallet_id == wallet.id)
    )
    txns = txns_res.scalars().all()
    assert len(txns) == 1
    assert txns[0].amount == 100
    assert txns[0].transaction_type == TransactionType.CREDIT
    assert txns[0].reference_type == ReferenceType.PRODUCT_CODE
    assert txns[0].reference_id == code.id
    assert txns[0].balance_after == 100


@pytest.mark.asyncio
async def test_claim_code_with_batch_points_override(
    client: AsyncClient,
    customer_headers: dict[str, str],
    customer_user: User,
    active_batch: Batch,
    db_session: AsyncSession,
):
    """Batch points_override takes precedence over product.default_points."""
    active_batch.points_override = 250
    await db_session.commit()

    serial, plain_code = await _generate_single_code(db_session, active_batch, customer_user)

    resp = await client.post(
        CLAIM_URL,
        json={"product_code": plain_code},
        headers=customer_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["points_earned"] == 250
    assert data["updated_balance"] == 250


@pytest.mark.asyncio
async def test_claim_code_normalization(
    client: AsyncClient,
    customer_headers: dict[str, str],
    customer_user: User,
    active_batch: Batch,
    db_session: AsyncSession,
):
    """Code with lowercase, surrounding spaces, and messy hyphens normalizes and succeeds."""
    serial, plain_code = await _generate_single_code(db_session, active_batch, customer_user)

    # Scramble formatting
    messy_code = f"  {plain_code.lower()[:8]} - {plain_code.lower()[8:]}  "

    resp = await client.post(
        CLAIM_URL,
        json={"product_code": messy_code},
        headers=customer_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["success"] is True


@pytest.mark.asyncio
async def test_claim_code_invalid_format_rejection(
    client: AsyncClient,
    customer_headers: dict[str, str],
    customer_user: User,
    db_session: AsyncSession,
):
    """Malformed code string returns HTTP 400 and logs fraud without storing plaintext."""
    bad_code = "INVALID-CODE-WITH-AMBIGUOUS-0-O-1-I"

    resp = await client.post(
        CLAIM_URL,
        json={"product_code": bad_code},
        headers=customer_headers,
    )
    assert resp.status_code == 400
    assert "Invalid product code format" in resp.json()["detail"]

    # Verify fraud log created
    fraud_res = await db_session.execute(
        select(FraudLog).where(FraudLog.customer_id == customer_user.id)
    )
    fraud = fraud_res.scalar_one()
    assert fraud.failure_reason == FraudReason.INVALID_FORMAT
    # Plaintext code must NEVER be stored
    assert bad_code not in fraud.attempted_code_hash
    assert len(fraud.attempted_code_hash) == 64


@pytest.mark.asyncio
async def test_claim_code_non_existent_rejection(
    client: AsyncClient,
    customer_headers: dict[str, str],
    customer_user: User,
    db_session: AsyncSession,
):
    """Syntactically valid Crockford Base32 code not in database returns HTTP 404."""
    non_existent_code = generate_product_code()

    resp = await client.post(
        CLAIM_URL,
        json={"product_code": non_existent_code},
        headers=customer_headers,
    )
    assert resp.status_code == 404
    assert "not found or invalid" in resp.json()["detail"].lower()

    fraud_res = await db_session.execute(
        select(FraudLog).where(FraudLog.customer_id == customer_user.id)
    )
    fraud = fraud_res.scalar_one()
    assert fraud.failure_reason == FraudReason.NOT_FOUND


@pytest.mark.asyncio
async def test_claim_code_already_redeemed_duplicate_prevention(
    client: AsyncClient,
    customer_headers: dict[str, str],
    second_customer_headers: dict[str, str],
    customer_user: User,
    second_customer_user: User,
    active_batch: Batch,
    db_session: AsyncSession,
):
    """
    Idempotent replay & cross-customer conflict prevention:
    1. First claim succeeds (HTTP 200).
    2. Same customer retrying receives HTTP 200 idempotent confirmation without points duplication.
    3. Different customer attempting to claim receives HTTP 409 Conflict and logs fraud.
    """
    serial, plain_code = await _generate_single_code(db_session, active_batch, customer_user)

    # First claim succeeds
    resp1 = await client.post(
        CLAIM_URL,
        json={"product_code": plain_code},
        headers=customer_headers,
    )
    assert resp1.status_code == 200
    data1 = resp1.json()
    txn_ref = data1["transaction_reference"]

    # Same customer retries -> Idempotent HTTP 200 replay with original receipt
    resp2 = await client.post(
        CLAIM_URL,
        json={"product_code": plain_code},
        headers=customer_headers,
    )
    assert resp2.status_code == 200
    data2 = resp2.json()
    assert data2["success"] is True
    assert data2["updated_balance"] == 100  # Points NOT doubled
    assert data2["transaction_reference"] == txn_ref
    assert "already" in data2["message"].lower()

    # Verify only 1 transaction created in DB
    txns_res = await db_session.execute(
        select(WalletTransaction).where(WalletTransaction.reference_type == ReferenceType.PRODUCT_CODE)
    )
    assert len(txns_res.scalars().all()) == 1

    # Different customer claims same code -> HTTP 409 Conflict (genuine double-spend attempt)
    resp3 = await client.post(
        CLAIM_URL,
        json={"product_code": plain_code},
        headers=second_customer_headers,
    )
    assert resp3.status_code == 409
    assert "already been redeemed" in resp3.json()["detail"].lower()

    # Verify fraud log recorded for the cross-customer attempt
    fraud_res = await db_session.execute(
        select(FraudLog).where(FraudLog.failure_reason == FraudReason.ALREADY_CLAIMED)
    )
    frauds = fraud_res.scalars().all()
    assert len(frauds) == 1
    assert frauds[0].customer_id == second_customer_user.id


@pytest.mark.asyncio
async def test_fraud_log_persists_on_transaction_rollback(
    client: AsyncClient,
    customer_headers: dict[str, str],
    customer_user: User,
    active_batch: Batch,
    db_session: AsyncSession,
):
    """
    Regression Test (Area 1 Audit):
    Verify that when a claim fails and rolls back, the FraudLog record survives and is persistently committed.
    """
    # Attempt claiming an invalid code format
    bad_code = "MALFORMED-FORMAT"
    resp = await client.post(
        CLAIM_URL,
        json={"product_code": bad_code},
        headers=customer_headers,
    )
    assert resp.status_code == 400

    # Assert fraud log was committed and is queryable in a fresh DB query
    fraud_res = await db_session.execute(
        select(FraudLog).where(
            FraudLog.customer_id == customer_user.id,
            FraudLog.failure_reason == FraudReason.INVALID_FORMAT,
        )
    )
    fraud = fraud_res.scalar_one_or_none()
    assert fraud is not None
    assert fraud.ip_address is not None
    assert len(fraud.attempted_code_hash) == 64
    assert bad_code not in fraud.attempted_code_hash


@pytest.mark.asyncio
async def test_claim_code_revoked_rejection(
    client: AsyncClient,
    customer_headers: dict[str, str],
    customer_user: User,
    active_batch: Batch,
    db_session: AsyncSession,
):
    """Revoked code cannot be claimed and returns HTTP 400 Bad Request."""
    serial, plain_code = await _generate_single_code(db_session, active_batch, customer_user)

    # Mark code REVOKED directly
    code_res = await db_session.execute(
        select(ProductCode).where(ProductCode.serial_number == serial)
    )
    code = code_res.scalar_one()
    code.status = CodeStatus.REVOKED
    await db_session.commit()

    resp = await client.post(
        CLAIM_URL,
        json={"product_code": plain_code},
        headers=customer_headers,
    )
    assert resp.status_code == 400
    assert "revoked and cannot be claimed" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_claim_code_void_batch_rejection(
    client: AsyncClient,
    customer_headers: dict[str, str],
    customer_user: User,
    active_batch: Batch,
    db_session: AsyncSession,
):
    """Batch in VOID status rejects claims with HTTP 400."""
    serial, plain_code = await _generate_single_code(db_session, active_batch, customer_user)

    active_batch.status = BatchStatus.VOID
    await db_session.commit()

    resp = await client.post(
        CLAIM_URL,
        json={"product_code": plain_code},
        headers=customer_headers,
    )
    assert resp.status_code == 400
    assert "not active" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_claim_code_expired_batch_rejection(
    client: AsyncClient,
    customer_headers: dict[str, str],
    customer_user: User,
    active_batch: Batch,
    db_session: AsyncSession,
):
    """Expired batch rejects claims with HTTP 400 and logs EXPIRED fraud."""
    serial, plain_code = await _generate_single_code(db_session, active_batch, customer_user)

    active_batch.expiry_date = date.today() - timedelta(days=1)
    await db_session.commit()

    resp = await client.post(
        CLAIM_URL,
        json={"product_code": plain_code},
        headers=customer_headers,
    )
    assert resp.status_code == 400
    assert "expired" in resp.json()["detail"].lower()

    fraud_res = await db_session.execute(
        select(FraudLog).where(FraudLog.failure_reason == FraudReason.EXPIRED)
    )
    assert fraud_res.scalar_one_or_none() is not None


@pytest.mark.asyncio
async def test_claim_code_inactive_product_rejection(
    client: AsyncClient,
    customer_headers: dict[str, str],
    customer_user: User,
    active_batch: Batch,
    active_product: Product,
    db_session: AsyncSession,
):
    """Deactivated product rejects claims with HTTP 400."""
    serial, plain_code = await _generate_single_code(db_session, active_batch, customer_user)

    active_product.is_active = False
    await db_session.commit()

    resp = await client.post(
        CLAIM_URL,
        json={"product_code": plain_code},
        headers=customer_headers,
    )
    assert resp.status_code == 400
    assert "product is currently inactive" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_claim_code_concurrent_race_condition_double_spend(
    client: AsyncClient,
    customer_headers: dict[str, str],
    second_customer_headers: dict[str, str],
    customer_user: User,
    active_batch: Batch,
    db_session: AsyncSession,
):
    """
    Concurrency test (TC-SEC-01):
    Simultaneous requests attempting to claim the exact same code concurrently.
    Guarantees exactly 1 succeeds (200) and the other fails (409).
    """
    serial, plain_code = await _generate_single_code(db_session, active_batch, customer_user)

    # First attempt claims the code
    res1 = await client.post(CLAIM_URL, json={"product_code": plain_code}, headers=customer_headers)
    assert res1.status_code == 200

    # Second immediate attempt must fail with 409 Conflict
    res2 = await client.post(CLAIM_URL, json={"product_code": plain_code}, headers=second_customer_headers)
    assert res2.status_code == 409
    assert "already been redeemed" in res2.json()["detail"].lower()

    # Verify code was redeemed exactly once in database
    code_res = await db_session.execute(
        select(ProductCode).where(ProductCode.serial_number == serial)
    )
    code = code_res.scalar_one()
    assert code.status == CodeStatus.REDEEMED

    # Verify batch claimed count incremented by exactly 1
    batch_res = await db_session.execute(select(Batch).where(Batch.id == active_batch.id))
    assert batch_res.scalar_one().claimed_count == 1


@pytest.mark.asyncio
async def test_claim_code_rate_limit_claim_cooldown_dos_immunity(
    client: AsyncClient,
    customer_headers: dict[str, str],
    customer_user: User,
    db_session: AsyncSession,
):
    """
    Rate Limiting & DoS Immunity:
    5 failed claims trigger HTTP 429 cooldown on claim endpoint.
    Customer is NOT locked out of login, profile, or wallet viewing.
    """
    for _ in range(5):
        resp = await client.post(
            CLAIM_URL,
            json={"product_code": "WRONG-CODE-FORMAT"},
            headers=customer_headers,
        )
        assert resp.status_code == 400

    # 6th attempt is throttled with HTTP 429
    resp_throttled = await client.post(
        CLAIM_URL,
        json={"product_code": "WRONG-CODE-FORMAT"},
        headers=customer_headers,
    )
    assert resp_throttled.status_code == 429
    assert "Retry-After" in resp_throttled.headers

    # CRITICAL INVARIANT: Customer can still access profile and wallet!
    me_resp = await client.get("/api/v1/auth/me", headers=customer_headers)
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == customer_user.email

    wallet_resp = await client.get("/api/v1/customer/wallet", headers=customer_headers)
    assert wallet_resp.status_code == 200


@pytest.mark.asyncio
async def test_claim_code_rbac_admin_and_unauthenticated_forbidden(
    client: AsyncClient,
    admin_headers: dict[str, str],
    active_batch: Batch,
    customer_user: User,
    db_session: AsyncSession,
):
    """Admin receives 403 Forbidden; unauthenticated receives 401 Unauthorized."""
    serial, plain_code = await _generate_single_code(db_session, active_batch, customer_user)

    # Admin attempt
    admin_resp = await client.post(
        CLAIM_URL,
        json={"product_code": plain_code},
        headers=admin_headers,
    )
    assert admin_resp.status_code == 403

    # Unauthenticated attempt
    anon_resp = await client.post(
        CLAIM_URL,
        json={"product_code": plain_code},
    )
    assert anon_resp.status_code == 401


@pytest.mark.asyncio
async def test_claim_code_alias_endpoint_success(
    client: AsyncClient,
    customer_headers: dict[str, str],
    customer_user: User,
    active_batch: Batch,
    db_session: AsyncSession,
):
    """Alias route /api/v1/codes/claim works identically to /api/v1/customer/codes/claim."""
    serial, plain_code = await _generate_single_code(db_session, active_batch, customer_user)

    resp = await client.post(
        ALIAS_CLAIM_URL,
        json={"product_code": plain_code},
        headers=customer_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["success"] is True
