"""
Integration tests for Admin Fulfillment APIs (/api/v1/admin/redemptions).
"""

import uuid
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog
from app.models.redemption import Redemption, RedemptionStatus
from app.models.reward import Reward
from app.models.user import User
from app.models.wallet import Wallet
from tests.fulfillment.conftest import fund_wallet

ADMIN_REDEMPTIONS_URL = "/api/v1/admin/redemptions"


async def _create_test_order(
    client: AsyncClient,
    customer_headers: dict[str, str],
    reward_id: uuid.UUID,
    shipping_address: str = "123 Manufacturing Lane, Building 4B, Detroit, MI 48201",
) -> dict:
    """Helper to place an order via customer redeem endpoint."""
    resp = await client.post(
        f"/api/v1/customer/rewards/{reward_id}/redeem",
        json={"shipping_address": shipping_address},
        headers=customer_headers,
    )
    assert resp.status_code == 200
    return resp.json()


@pytest.mark.asyncio
async def test_admin_list_redemptions_and_privacy(
    client: AsyncClient,
    admin_headers: dict[str, str],
    customer_headers: dict[str, str],
    customer_user: User,
    physical_reward: Reward,
    db_session: AsyncSession,
):
    """
    Admin can list redemptions with pagination.
    Data Privacy Check: shipping_address must NOT be exposed in list view.
    """
    await fund_wallet(db_session, customer_user.id, amount=1000)
    order_data = await _create_test_order(client, customer_headers, physical_reward.id)

    resp = await client.get(ADMIN_REDEMPTIONS_URL, headers=admin_headers)
    assert resp.status_code == 200
    data = resp.json()

    assert data["total"] >= 1
    assert data["page"] == 1
    assert data["page_size"] == 20

    items = data["items"]
    found = [item for item in items if item["id"] == order_data["redemption_id"]]
    assert len(found) == 1
    target = found[0]

    # Verify order metadata
    assert target["reward_name"] == physical_reward.name
    assert target["status"] == "PENDING"
    assert target["customer_email"] == customer_user.email

    # Privacy verification: shipping_address must NOT be in list response
    assert "shipping_address" not in target


@pytest.mark.asyncio
async def test_admin_filter_and_search(
    client: AsyncClient,
    admin_headers: dict[str, str],
    customer_headers: dict[str, str],
    customer_user: User,
    physical_reward: Reward,
    db_session: AsyncSession,
):
    """Admin can filter by status and search by reward name or customer email."""
    await fund_wallet(db_session, customer_user.id, amount=1000)
    await _create_test_order(client, customer_headers, physical_reward.id)

    # 1. Filter by status=PENDING
    resp = await client.get(f"{ADMIN_REDEMPTIONS_URL}?status=PENDING", headers=admin_headers)
    assert resp.status_code == 200
    for item in resp.json()["items"]:
        assert item["status"] == "PENDING"

    # 2. Filter by status=SHIPPED (should be 0 initially)
    resp = await client.get(f"{ADMIN_REDEMPTIONS_URL}?status=SHIPPED", headers=admin_headers)
    assert resp.status_code == 200
    assert resp.json()["total"] == 0

    # 3. Search by partial reward name
    resp = await client.get(f"{ADMIN_REDEMPTIONS_URL}?search=Torque", headers=admin_headers)
    assert resp.status_code == 200
    assert resp.json()["total"] >= 1

    # 4. Search by partial customer email
    resp = await client.get(f"{ADMIN_REDEMPTIONS_URL}?search=order_customer", headers=admin_headers)
    assert resp.status_code == 200
    assert resp.json()["total"] >= 1


@pytest.mark.asyncio
async def test_admin_get_redemption_detail(
    client: AsyncClient,
    admin_headers: dict[str, str],
    customer_headers: dict[str, str],
    customer_user: User,
    physical_reward: Reward,
    db_session: AsyncSession,
):
    """Admin detail endpoint returns full order info including confirmed shipping address."""
    await fund_wallet(db_session, customer_user.id, amount=1000)
    addr = "789 Assembly Plant Road, Bay 3, Cleveland, OH 44101"
    order_data = await _create_test_order(client, customer_headers, physical_reward.id, shipping_address=addr)
    redemption_id = order_data["redemption_id"]

    resp = await client.get(f"{ADMIN_REDEMPTIONS_URL}/{redemption_id}", headers=admin_headers)
    assert resp.status_code == 200
    detail = resp.json()

    assert detail["id"] == redemption_id
    assert detail["customer_email"] == customer_user.email
    assert detail["customer_name"] == customer_user.full_name
    assert detail["reward_name"] == physical_reward.name
    assert detail["shipping_address"] == addr
    assert detail["status"] == "PENDING"
    assert detail["shipped_at"] is None
    assert detail["delivered_at"] is None


@pytest.mark.asyncio
async def test_admin_lifecycle_pending_to_shipped_to_delivered(
    client: AsyncClient,
    admin_headers: dict[str, str],
    customer_headers: dict[str, str],
    customer_user: User,
    physical_reward: Reward,
    db_session: AsyncSession,
):
    """
    Standard physical fulfillment workflow:
    PENDING -> SHIPPED -> DELIVERED
    Verifies timestamps, status transitions, and audit logs.
    """
    await fund_wallet(db_session, customer_user.id, amount=1000)
    order_data = await _create_test_order(client, customer_headers, physical_reward.id)
    redemption_id = order_data["redemption_id"]

    # 1. Transition PENDING -> SHIPPED
    ship_resp = await client.patch(
        f"{ADMIN_REDEMPTIONS_URL}/{redemption_id}/status",
        json={"status": "SHIPPED", "notes": "Carrier: DHL, Tracking: 1234567890"},
        headers=admin_headers,
    )
    assert ship_resp.status_code == 200
    ship_data = ship_resp.json()
    assert ship_data["status"] == "SHIPPED"
    assert ship_data["shipped_at"] is not None
    assert ship_data["delivered_at"] is None

    # Check AuditLog for SHIP_REDEMPTION
    audit_ship = (
        await db_session.execute(
            select(AuditLog).where(
                AuditLog.target_id == uuid.UUID(redemption_id),
                AuditLog.action == "SHIP_REDEMPTION",
            )
        )
    ).scalar_one_or_none()
    assert audit_ship is not None
    assert "1234567890" in audit_ship.change_diff

    # 2. Transition SHIPPED -> DELIVERED
    deliver_resp = await client.patch(
        f"{ADMIN_REDEMPTIONS_URL}/{redemption_id}/status",
        json={"status": "DELIVERED", "notes": "Signed by recipient"},
        headers=admin_headers,
    )
    assert deliver_resp.status_code == 200
    deliv_data = deliver_resp.json()
    assert deliv_data["status"] == "DELIVERED"
    assert deliv_data["shipped_at"] is not None
    assert deliv_data["delivered_at"] is not None

    # Check AuditLog for DELIVER_REDEMPTION
    audit_deliv = (
        await db_session.execute(
            select(AuditLog).where(
                AuditLog.target_id == uuid.UUID(redemption_id),
                AuditLog.action == "DELIVER_REDEMPTION",
            )
        )
    ).scalar_one_or_none()
    assert audit_deliv is not None


@pytest.mark.asyncio
async def test_admin_invalid_status_transitions(
    client: AsyncClient,
    admin_headers: dict[str, str],
    customer_headers: dict[str, str],
    customer_user: User,
    physical_reward: Reward,
    db_session: AsyncSession,
):
    """
    Rejects invalid state transitions:
    - PENDING directly to DELIVERED (Must be SHIPPED first)
    - Already in same status
    - Transitions on terminal states (DELIVERED)
    - SHIPPED to REJECTED (Only PENDING can be rejected)
    """
    await fund_wallet(db_session, customer_user.id, amount=1000)
    order_data = await _create_test_order(client, customer_headers, physical_reward.id)
    redemption_id = order_data["redemption_id"]

    # 1. PENDING -> DELIVERED directly rejected
    resp = await client.patch(
        f"{ADMIN_REDEMPTIONS_URL}/{redemption_id}/status",
        json={"status": "DELIVERED"},
        headers=admin_headers,
    )
    assert resp.status_code == 400
    assert "only shipped redemptions can be transitioned to delivered" in resp.json()["detail"].lower()

    # 2. Same status update rejected
    resp = await client.patch(
        f"{ADMIN_REDEMPTIONS_URL}/{redemption_id}/status",
        json={"status": "PENDING"},
        headers=admin_headers,
    )
    assert resp.status_code == 400

    # 3. Transition to SHIPPED
    await client.patch(
        f"{ADMIN_REDEMPTIONS_URL}/{redemption_id}/status",
        json={"status": "SHIPPED"},
        headers=admin_headers,
    )

    # 4. SHIPPED -> REJECTED rejected (Only PENDING can be rejected)
    resp = await client.patch(
        f"{ADMIN_REDEMPTIONS_URL}/{redemption_id}/status",
        json={"status": "REJECTED", "notes": "Cannot reject in-transit order"},
        headers=admin_headers,
    )
    assert resp.status_code == 400
    assert "only pending redemptions can be rejected" in resp.json()["detail"].lower()

    # 5. Transition to DELIVERED
    await client.patch(
        f"{ADMIN_REDEMPTIONS_URL}/{redemption_id}/status",
        json={"status": "DELIVERED"},
        headers=admin_headers,
    )

    # 6. Any update on DELIVERED rejected (terminal)
    resp = await client.patch(
        f"{ADMIN_REDEMPTIONS_URL}/{redemption_id}/status",
        json={"status": "SHIPPED"},
        headers=admin_headers,
    )
    assert resp.status_code == 400
    assert "terminal status" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_admin_rbac_and_unauthorized(
    client: AsyncClient,
    customer_headers: dict[str, str],
):
    """Customer role receives 403 Forbidden on admin fulfillment endpoints; unauthenticated receives 401."""
    # Customer trying admin endpoint
    resp = await client.get(ADMIN_REDEMPTIONS_URL, headers=customer_headers)
    assert resp.status_code == 403

    # Unauthenticated
    resp = await client.get(ADMIN_REDEMPTIONS_URL)
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_admin_shipping_tracking_number_persistence_and_detail(
    client: AsyncClient,
    admin_headers: dict[str, str],
    customer_headers: dict[str, str],
    customer_user: User,
    physical_reward: Reward,
    db_session: AsyncSession,
):
    """
    Tracking number is persisted to redemption entity and returned in detail responses.
    Whitespace is trimmed automatically.
    """
    await fund_wallet(db_session, customer_user.id, amount=1000)
    order_data = await _create_test_order(client, customer_headers, physical_reward.id)
    redemption_id = order_data["redemption_id"]

    # 1. Ship order with tracking number (with surrounding whitespace)
    ship_resp = await client.patch(
        f"{ADMIN_REDEMPTIONS_URL}/{redemption_id}/status",
        json={"status": "SHIPPED", "tracking_number": "   FEDEX-9876543210   ", "notes": "Dispatched"},
        headers=admin_headers,
    )
    assert ship_resp.status_code == 200
    ship_data = ship_resp.json()
    assert ship_data["status"] == "SHIPPED"
    assert ship_data["tracking_number"] == "FEDEX-9876543210"

    # 2. Verify in database
    db_order = (await db_session.execute(select(Redemption).where(Redemption.id == uuid.UUID(redemption_id)))).scalar_one()
    assert db_order.tracking_number == "FEDEX-9876543210"
    assert db_order.shipped_at is not None

    # 3. Verify in Admin detail endpoint
    detail_resp = await client.get(f"{ADMIN_REDEMPTIONS_URL}/{redemption_id}", headers=admin_headers)
    assert detail_resp.status_code == 200
    assert detail_resp.json()["tracking_number"] == "FEDEX-9876543210"

    # 4. Verify in Customer detail endpoint
    cust_detail = await client.get(f"/api/v1/customer/redemptions/{redemption_id}", headers=customer_headers)
    assert cust_detail.status_code == 200
    assert cust_detail.json()["tracking_number"] == "FEDEX-9876543210"


@pytest.mark.asyncio
async def test_admin_shipping_tracking_number_validation(
    client: AsyncClient,
    admin_headers: dict[str, str],
    customer_headers: dict[str, str],
    customer_user: User,
    physical_reward: Reward,
    db_session: AsyncSession,
):
    """Tracking number validation: cannot be blank if supplied; cannot be passed for non-SHIPPED statuses."""
    await fund_wallet(db_session, customer_user.id, amount=1000)
    order_data = await _create_test_order(client, customer_headers, physical_reward.id)
    redemption_id = order_data["redemption_id"]

    # 1. Empty tracking number rejected
    resp = await client.patch(
        f"{ADMIN_REDEMPTIONS_URL}/{redemption_id}/status",
        json={"status": "SHIPPED", "tracking_number": "   "},
        headers=admin_headers,
    )
    assert resp.status_code == 422

    # 2. Tracking number supplied for non-SHIPPED status (e.g. DELIVERED or REJECTED)
    resp2 = await client.patch(
        f"{ADMIN_REDEMPTIONS_URL}/{redemption_id}/status",
        json={"status": "REJECTED", "tracking_number": "TRACK123", "rejection_reason": "Item unavailable"},
        headers=admin_headers,
    )
    assert resp2.status_code == 422


@pytest.mark.asyncio
async def test_admin_rejection_mandatory_reason_and_persistence(
    client: AsyncClient,
    admin_headers: dict[str, str],
    customer_headers: dict[str, str],
    customer_user: User,
    physical_reward: Reward,
    db_session: AsyncSession,
):
    """
    Admin rejection mandates a non-empty reason.
    Missing or whitespace-only reason returns 422.
    Valid reason is persisted to redemption.rejection_reason and returned in detail responses.
    No refund is executed when rejection validation fails.
    """
    initial_balance = 1000
    await fund_wallet(db_session, customer_user.id, amount=initial_balance)
    order_data = await _create_test_order(client, customer_headers, physical_reward.id)
    redemption_id = order_data["redemption_id"]

    # 1. Missing rejection reason -> 422
    resp1 = await client.patch(
        f"{ADMIN_REDEMPTIONS_URL}/{redemption_id}/status",
        json={"status": "REJECTED"},
        headers=admin_headers,
    )
    assert resp1.status_code == 422

    # 2. Empty/whitespace rejection reason -> 422
    resp2 = await client.patch(
        f"{ADMIN_REDEMPTIONS_URL}/{redemption_id}/status",
        json={"status": "REJECTED", "rejection_reason": "   "},
        headers=admin_headers,
    )
    assert resp2.status_code == 422

    # Verify NO refund occurred after failed validation
    wallet = (await db_session.execute(select(Wallet).where(Wallet.customer_id == customer_user.id))).scalar_one()
    assert wallet.balance == initial_balance - physical_reward.points_required

    # 3. Valid rejection reason -> 200 OK & persisted
    reason_text = "Factory packaging defective; SKU recalled for inspection"
    resp3 = await client.patch(
        f"{ADMIN_REDEMPTIONS_URL}/{redemption_id}/status",
        json={"status": "REJECTED", "rejection_reason": reason_text},
        headers=admin_headers,
    )
    assert resp3.status_code == 200
    data = resp3.json()
    assert data["status"] == "REJECTED"
    assert data["rejection_reason"] == reason_text

    # 4. Verify in DB
    db_order = (await db_session.execute(select(Redemption).where(Redemption.id == uuid.UUID(redemption_id)))).scalar_one()
    assert db_order.status == RedemptionStatus.REJECTED
    assert db_order.rejection_reason == reason_text

    # 5. Verify in Customer detail response
    cust_resp = await client.get(f"/api/v1/customer/redemptions/{redemption_id}", headers=customer_headers)
    assert cust_resp.status_code == 200
    assert cust_resp.json()["rejection_reason"] == reason_text
