"""
Unit and Integration tests for Customer Rewards Catalog APIs (/api/v1/customer/rewards).
"""

import uuid
import pytest
from httpx import AsyncClient

from app.models.reward import Reward

CUSTOMER_REWARDS_URL = "/api/v1/customer/rewards"


@pytest.mark.asyncio
async def test_customer_list_rewards_shows_only_active(
    client: AsyncClient,
    customer_headers: dict[str, str],
    active_reward: Reward,
    inactive_reward: Reward,
):
    """Customer catalog lists only ACTIVE rewards; INACTIVE rewards are strictly omitted."""
    resp = await client.get(CUSTOMER_REWARDS_URL, headers=customer_headers)
    assert resp.status_code == 200
    data = resp.json()
    item_ids = [item["id"] for item in data["items"]]
    assert str(active_reward.id) in item_ids
    assert str(inactive_reward.id) not in item_ids


@pytest.mark.asyncio
async def test_customer_list_rewards_pagination(
    client: AsyncClient,
    customer_headers: dict[str, str],
    active_reward: Reward,
):
    """Customer rewards list respects page and page_size parameters."""
    resp = await client.get(f"{CUSTOMER_REWARDS_URL}?page=1&page_size=1", headers=customer_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["items"]) == 1
    assert data["page"] == 1
    assert data["page_size"] == 1
    assert data["total"] >= 1


@pytest.mark.asyncio
async def test_customer_list_rewards_search(
    client: AsyncClient,
    customer_headers: dict[str, str],
    active_reward: Reward,
):
    """Customer can search rewards by name."""
    resp = await client.get(f"{CUSTOMER_REWARDS_URL}?search=Multi-Tool", headers=customer_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 1
    assert data["items"][0]["name"] == active_reward.name

    # Non-matching search
    no_match_resp = await client.get(f"{CUSTOMER_REWARDS_URL}?search=NonExistentGadgetXYZ", headers=customer_headers)
    assert no_match_resp.status_code == 200
    assert no_match_resp.json()["total"] == 0


@pytest.mark.asyncio
async def test_customer_get_active_reward_success(
    client: AsyncClient,
    customer_headers: dict[str, str],
    active_reward: Reward,
):
    """Customer can view details of an active reward."""
    resp = await client.get(f"{CUSTOMER_REWARDS_URL}/{active_reward.id}", headers=customer_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["id"] == str(active_reward.id)
    assert data["name"] == active_reward.name
    assert data["points_required"] == active_reward.points_required
    assert data["stock_quantity"] == active_reward.stock_quantity


@pytest.mark.asyncio
async def test_customer_get_inactive_reward_returns_404(
    client: AsyncClient,
    customer_headers: dict[str, str],
    inactive_reward: Reward,
):
    """Customer attempting to fetch an inactive reward receives 404 Not Found."""
    resp = await client.get(f"{CUSTOMER_REWARDS_URL}/{inactive_reward.id}", headers=customer_headers)
    assert resp.status_code == 404
    assert "not found or currently unavailable" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_customer_get_nonexistent_reward_returns_404(
    client: AsyncClient,
    customer_headers: dict[str, str],
):
    """Random non-existent UUID returns 404."""
    resp = await client.get(f"{CUSTOMER_REWARDS_URL}/{uuid.uuid4()}", headers=customer_headers)
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_customer_endpoints_unauthenticated_rejected(
    client: AsyncClient,
    active_reward: Reward,
):
    """Unauthenticated requests are rejected with 401."""
    resp_list = await client.get(CUSTOMER_REWARDS_URL)
    assert resp_list.status_code == 401

    resp_detail = await client.get(f"{CUSTOMER_REWARDS_URL}/{active_reward.id}")
    assert resp_detail.status_code == 401


@pytest.mark.asyncio
async def test_customer_catalog_does_not_expose_sensitive_internal_fields(
    client: AsyncClient,
    customer_headers: dict[str, str],
    active_reward: Reward,
):
    """Customer responses omit sensitive internal attributes."""
    resp = await client.get(f"{CUSTOMER_REWARDS_URL}/{active_reward.id}", headers=customer_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "admin_id" not in data
    assert "internal_notes" not in data
    assert "cost_price" not in data
