"""
Integration tests for Customer Fulfillment & Order History APIs.
"""

import uuid
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog
from app.models.reward import Reward
from app.models.user import User
from tests.fulfillment.conftest import fund_wallet

CUSTOMER_REDEMPTIONS_URL = "/api/v1/customer/redemptions"


@pytest.mark.asyncio
async def test_physical_reward_requires_shipping_address(
    client: AsyncClient,
    customer_headers: dict[str, str],
    customer_user: User,
    physical_reward: Reward,
    db_session: AsyncSession,
):
    """
    Physical rewards mandate a valid shipping address (minimum 10 characters).
    Initial status must be PENDING.
    """
    await fund_wallet(db_session, customer_user.id, amount=500)
    url = f"/api/v1/customer/rewards/{physical_reward.id}/redeem"

    # 1. Missing payload / empty address
    resp = await client.post(url, json={}, headers=customer_headers)
    assert resp.status_code == 400
    assert "shipping address is required" in resp.json()["detail"].lower()

    # 2. Too short address (< 10 chars)
    resp = await client.post(url, json={"shipping_address": "Short St"}, headers=customer_headers)
    assert resp.status_code == 400
    assert "minimum 10 characters" in resp.json()["detail"].lower()

    # 3. "N/A" rejected
    resp = await client.post(url, json={"shipping_address": "N/A"}, headers=customer_headers)
    assert resp.status_code == 400

    # 4. Valid address -> Initial status PENDING
    valid_addr = "100 Industrial Parkway, Warehouse Dock 5, Akron, OH 44301"
    resp = await client.post(url, json={"shipping_address": valid_addr}, headers=customer_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "PENDING"
    assert data["points_spent"] == physical_reward.points_required


@pytest.mark.asyncio
async def test_digital_voucher_completes_immediately(
    client: AsyncClient,
    customer_headers: dict[str, str],
    customer_user: User,
    digital_reward: Reward,
    db_session: AsyncSession,
):
    """Digital vouchers do not require shipping and transition immediately to COMPLETED."""
    await fund_wallet(db_session, customer_user.id, amount=500)
    url = f"/api/v1/customer/rewards/{digital_reward.id}/redeem"

    # No shipping address provided
    resp = await client.post(url, json={}, headers=customer_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "COMPLETED"


@pytest.mark.asyncio
async def test_customer_list_orders_and_isolation(
    client: AsyncClient,
    customer_headers: dict[str, str],
    second_customer_headers: dict[str, str],
    customer_user: User,
    second_customer_user: User,
    physical_reward: Reward,
    db_session: AsyncSession,
):
    """
    Customer can list their own orders. Orders from other customers are isolated.
    Privacy: shipping_address is omitted from list view.
    """
    await fund_wallet(db_session, customer_user.id, amount=1000)
    await fund_wallet(db_session, second_customer_user.id, amount=1000)

    # Alice creates 1 order
    resp1 = await client.post(
        f"/api/v1/customer/rewards/{physical_reward.id}/redeem",
        json={"shipping_address": "123 Alice Avenue, Suite 1, Detroit, MI 48201"},
        headers=customer_headers,
    )
    alice_order_id = resp1.json()["redemption_id"]

    # Bob creates 1 order
    resp2 = await client.post(
        f"/api/v1/customer/rewards/{physical_reward.id}/redeem",
        json={"shipping_address": "456 Bob Boulevard, Suite 2, Detroit, MI 48202"},
        headers=second_customer_headers,
    )
    bob_order_id = resp2.json()["redemption_id"]

    # Alice views her list
    alice_list_resp = await client.get(CUSTOMER_REDEMPTIONS_URL, headers=customer_headers)
    assert alice_list_resp.status_code == 200
    alice_items = alice_list_resp.json()["items"]
    alice_ids = [item["id"] for item in alice_items]

    assert alice_order_id in alice_ids
    assert bob_order_id not in alice_ids

    # Privacy verification: shipping_address not present in list item
    assert "shipping_address" not in alice_items[0]


@pytest.mark.asyncio
async def test_customer_detail_and_anti_enumeration(
    client: AsyncClient,
    customer_headers: dict[str, str],
    second_customer_headers: dict[str, str],
    customer_user: User,
    second_customer_user: User,
    physical_reward: Reward,
    db_session: AsyncSession,
):
    """
    Customer can view full details of their own order (including shipping_address).
    Viewing another customer's order ID returns HTTP 404 (anti-enumeration).
    """
    await fund_wallet(db_session, customer_user.id, amount=500)
    addr = "555 Secured Logistics Lane, Building 9, Detroit, MI 48201"
    resp = await client.post(
        f"/api/v1/customer/rewards/{physical_reward.id}/redeem",
        json={"shipping_address": addr},
        headers=customer_headers,
    )
    order_id = resp.json()["redemption_id"]

    # 1. Alice views her own order
    own_resp = await client.get(f"{CUSTOMER_REDEMPTIONS_URL}/{order_id}", headers=customer_headers)
    assert own_resp.status_code == 200
    data = own_resp.json()
    assert data["id"] == order_id
    assert data["shipping_address"] == addr
    assert data["status"] == "PENDING"

    # 2. Bob attempts to view Alice's order -> 404 Not Found (Anti-enumeration)
    other_resp = await client.get(f"{CUSTOMER_REDEMPTIONS_URL}/{order_id}", headers=second_customer_headers)
    assert other_resp.status_code == 404

    # 3. Nonexistent ID -> 404 Not Found
    random_id = uuid.uuid4()
    not_found_resp = await client.get(f"{CUSTOMER_REDEMPTIONS_URL}/{random_id}", headers=customer_headers)
    assert not_found_resp.status_code == 404


@pytest.mark.asyncio
async def test_customer_update_shipping_address(
    client: AsyncClient,
    admin_headers: dict[str, str],
    customer_headers: dict[str, str],
    customer_user: User,
    physical_reward: Reward,
    db_session: AsyncSession,
):
    """
    Customer can update shipping address while PENDING.
    Once order transitions to SHIPPED, address updates are rejected.
    Privacy check: shipping address text is NOT stored in audit logs.
    """
    await fund_wallet(db_session, customer_user.id, amount=500)
    initial_addr = "111 Original Street, Warehouse Dock A, Detroit, MI 48201"
    resp = await client.post(
        f"/api/v1/customer/rewards/{physical_reward.id}/redeem",
        json={"shipping_address": initial_addr},
        headers=customer_headers,
    )
    order_id = resp.json()["redemption_id"]

    # 1. Update address while PENDING
    new_addr = "222 Updated Boulevard, Delivery Gate 4, Detroit, MI 48202"
    patch_resp = await client.patch(
        f"{CUSTOMER_REDEMPTIONS_URL}/{order_id}/address",
        json={"shipping_address": new_addr},
        headers=customer_headers,
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["shipping_address"] == new_addr

    # Privacy verification: AuditLog does NOT contain the address plaintext
    audit = (
        await db_session.execute(
            select(AuditLog).where(
                AuditLog.target_id == uuid.UUID(order_id),
                AuditLog.action == "UPDATE_SHIPPING_ADDRESS",
            )
        )
    ).scalar_one_or_none()
    assert audit is not None
    assert new_addr not in audit.change_diff

    # 2. Too short address update rejected
    short_resp = await client.patch(
        f"{CUSTOMER_REDEMPTIONS_URL}/{order_id}/address",
        json={"shipping_address": "Short Rd"},
        headers=customer_headers,
    )
    assert short_resp.status_code == 422 or short_resp.status_code == 400

    # 3. Admin ships the order
    await client.patch(
        f"/api/v1/admin/redemptions/{order_id}/status",
        json={"status": "SHIPPED"},
        headers=admin_headers,
    )

    # 4. Attempt to update address after SHIPPED -> 400 Bad Request
    fail_resp = await client.patch(
        f"{CUSTOMER_REDEMPTIONS_URL}/{order_id}/address",
        json={"shipping_address": "333 Late Address Street, Apt 10, Detroit, MI 48203"},
        headers=customer_headers,
    )
    assert fail_resp.status_code == 400
    assert "only be updated while order is in pending status" in fail_resp.json()["detail"].lower()
