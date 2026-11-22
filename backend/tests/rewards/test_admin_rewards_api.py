"""
Unit and Integration tests for Admin Rewards Management APIs (/api/v1/admin/rewards).
"""

import uuid
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.redemption import Redemption, RedemptionStatus
from app.models.reward import Reward, RewardStatus
from app.models.user import User

ADMIN_REWARDS_URL = "/api/v1/admin/rewards"


@pytest.mark.asyncio
async def test_admin_create_reward_success(
    client: AsyncClient, admin_headers: dict[str, str], db_session: AsyncSession
):
    """Admin can create a valid reward in the catalog."""
    payload = {
        "name": "Heavy Duty Torque Wrench",
        "description": "Professional 1/2-inch drive click torque wrench.",
        "image_url": "https://factory.com/rewards/wrench.png",
        "points_required": 300,
        "stock_quantity": 25,
        "status": "ACTIVE",
    }
    resp = await client.post(ADMIN_REWARDS_URL, json=payload, headers=admin_headers)
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == payload["name"]
    assert data["points_required"] == 300
    assert data["stock_quantity"] == 25
    assert data["redeemed_count"] == 0
    assert data["status"] == "ACTIVE"
    assert "id" in data

    # Verify database persistence
    reward_id = uuid.UUID(data["id"])
    db_reward = (await db_session.execute(select(Reward).where(Reward.id == reward_id))).scalar_one()
    assert db_reward.name == payload["name"]
    assert db_reward.is_active is True


@pytest.mark.asyncio
async def test_admin_create_reward_validation_errors(
    client: AsyncClient, admin_headers: dict[str, str]
):
    """Zero or negative points, negative stock, and empty names are rejected."""
    # Blank name
    resp = await client.post(
        ADMIN_REWARDS_URL,
        json={"name": "   ", "points_required": 100, "stock_quantity": 5},
        headers=admin_headers,
    )
    assert resp.status_code in (400, 422)

    # Zero points
    resp = await client.post(
        ADMIN_REWARDS_URL,
        json={"name": "Free Mug", "points_required": 0, "stock_quantity": 5},
        headers=admin_headers,
    )
    assert resp.status_code in (400, 422)

    # Negative points
    resp = await client.post(
        ADMIN_REWARDS_URL,
        json={"name": "Negative Item", "points_required": -50, "stock_quantity": 5},
        headers=admin_headers,
    )
    assert resp.status_code in (400, 422)

    # Negative stock
    resp = await client.post(
        ADMIN_REWARDS_URL,
        json={"name": "Negative Stock", "points_required": 50, "stock_quantity": -1},
        headers=admin_headers,
    )
    assert resp.status_code in (400, 422)


@pytest.mark.asyncio
async def test_admin_list_rewards_pagination_and_search(
    client: AsyncClient, admin_headers: dict[str, str], active_reward: Reward, inactive_reward: Reward
):
    """Admin can list rewards with pagination and name search."""
    # List all
    resp = await client.get(ADMIN_REWARDS_URL, headers=admin_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] >= 2
    assert len(data["items"]) >= 2

    # Search for active reward
    search_resp = await client.get(f"{ADMIN_REWARDS_URL}?search=Multi-Tool", headers=admin_headers)
    assert search_resp.status_code == 200
    search_data = search_resp.json()
    assert search_data["total"] == 1
    assert search_data["items"][0]["name"] == active_reward.name


@pytest.mark.asyncio
async def test_admin_list_rewards_status_filter(
    client: AsyncClient, admin_headers: dict[str, str], active_reward: Reward, inactive_reward: Reward
):
    """Admin can filter rewards by ACTIVE or INACTIVE status."""
    # Filter ACTIVE
    active_resp = await client.get(f"{ADMIN_REWARDS_URL}?status=ACTIVE", headers=admin_headers)
    assert active_resp.status_code == 200
    active_data = active_resp.json()
    assert all(r["status"] == "ACTIVE" for r in active_data["items"])

    # Filter INACTIVE
    inactive_resp = await client.get(f"{ADMIN_REWARDS_URL}?status=INACTIVE", headers=admin_headers)
    assert inactive_resp.status_code == 200
    inactive_data = inactive_resp.json()
    assert all(r["status"] == "INACTIVE" for r in inactive_data["items"])


@pytest.mark.asyncio
async def test_admin_get_reward_by_id(
    client: AsyncClient, admin_headers: dict[str, str], active_reward: Reward
):
    """Admin can retrieve full metadata for a reward by ID."""
    resp = await client.get(f"{ADMIN_REWARDS_URL}/{active_reward.id}", headers=admin_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["id"] == str(active_reward.id)
    assert data["name"] == active_reward.name
    assert data["points_required"] == active_reward.points_required
    assert data["stock_quantity"] == active_reward.stock_quantity


@pytest.mark.asyncio
async def test_admin_get_reward_not_found(client: AsyncClient, admin_headers: dict[str, str]):
    """Querying a non-existent UUID returns 404."""
    resp = await client.get(f"{ADMIN_REWARDS_URL}/{uuid.uuid4()}", headers=admin_headers)
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_admin_update_reward_success(
    client: AsyncClient, admin_headers: dict[str, str], active_reward: Reward
):
    """Admin can update reward name, points required, and stock quantity."""
    payload = {
        "name": "Updated Titanium Multi-Tool",
        "points_required": 180,
        "stock_quantity": 40,
    }
    resp = await client.put(f"{ADMIN_REWARDS_URL}/{active_reward.id}", json=payload, headers=admin_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["name"] == "Updated Titanium Multi-Tool"
    assert data["points_required"] == 180
    assert data["stock_quantity"] == 40


@pytest.mark.asyncio
async def test_admin_update_reward_invalid_data(
    client: AsyncClient, admin_headers: dict[str, str], active_reward: Reward
):
    """Updating with invalid negative points or empty name is rejected."""
    resp = await client.put(
        f"{ADMIN_REWARDS_URL}/{active_reward.id}",
        json={"points_required": -10},
        headers=admin_headers,
    )
    assert resp.status_code in (400, 422)

    resp = await client.put(
        f"{ADMIN_REWARDS_URL}/{active_reward.id}",
        json={"name": "   "},
        headers=admin_headers,
    )
    assert resp.status_code in (400, 422)


@pytest.mark.asyncio
async def test_admin_update_reward_status_toggle(
    client: AsyncClient, admin_headers: dict[str, str], active_reward: Reward
):
    """Admin can toggle reward status between ACTIVE and INACTIVE."""
    # Deactivate
    resp = await client.patch(
        f"{ADMIN_REWARDS_URL}/{active_reward.id}/status",
        json={"status": "INACTIVE"},
        headers=admin_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "INACTIVE"

    # Reactivate
    resp2 = await client.patch(
        f"{ADMIN_REWARDS_URL}/{active_reward.id}/status",
        json={"status": "ACTIVE"},
        headers=admin_headers,
    )
    assert resp2.status_code == 200
    assert resp2.json()["status"] == "ACTIVE"


@pytest.mark.asyncio
async def test_admin_delete_reward_success_when_no_redemptions(
    client: AsyncClient, admin_headers: dict[str, str], db_session: AsyncSession
):
    """Admin can delete a reward if zero redemptions have been made."""
    reward = Reward(
        id=uuid.uuid4(),
        name="Temporary Trial Sticker",
        points_required=10,
        stock_quantity=100,
        status=RewardStatus.ACTIVE,
    )
    db_session.add(reward)
    await db_session.commit()

    resp = await client.delete(f"{ADMIN_REWARDS_URL}/{reward.id}", headers=admin_headers)
    assert resp.status_code == 204

    # Verify deleted
    get_resp = await client.get(f"{ADMIN_REWARDS_URL}/{reward.id}", headers=admin_headers)
    assert get_resp.status_code == 404


@pytest.mark.asyncio
async def test_admin_delete_reward_fails_when_redemptions_exist(
    client: AsyncClient,
    admin_headers: dict[str, str],
    active_reward: Reward,
    customer_user: User,
    db_session: AsyncSession,
):
    """Deleting a reward with existing redemption history is forbidden (HTTP 400)."""
    # Create a redemption record referencing the reward
    redemption = Redemption(
        id=uuid.uuid4(),
        customer_id=customer_user.id,
        reward_id=active_reward.id,
        points_spent=active_reward.points_required,
        status=RedemptionStatus.COMPLETED,
    )
    db_session.add(redemption)
    await db_session.commit()

    resp = await client.delete(f"{ADMIN_REWARDS_URL}/{active_reward.id}", headers=admin_headers)
    assert resp.status_code == 400
    assert "redemption history" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_admin_endpoints_reject_unauthenticated_and_customers(
    client: AsyncClient, customer_headers: dict[str, str]
):
    """Unauthenticated returns 401; Customer returns 403."""
    # Unauthenticated
    resp_anon = await client.get(ADMIN_REWARDS_URL)
    assert resp_anon.status_code == 401

    # Customer
    resp_cust = await client.get(ADMIN_REWARDS_URL, headers=customer_headers)
    assert resp_cust.status_code == 403
