"""Comprehensive tests for Admin Product Management APIs (/api/v1/admin/products)."""

import uuid
import pytest
from httpx import AsyncClient

from app.models.product import Product

BASE_URL = "/api/v1/admin/products"


# ---------------------------------------------------------------------------
# Product Creation Tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_admin_create_product_success(client: AsyncClient, admin_headers: dict[str, str]):
    """Admin can create a valid product with points, SKU, and metadata."""
    payload = {
        "name": "Brushless Impact Driver 18V",
        "sku": "IMP-18V-001",
        "description": "High torque cordless impact driver",
        "category": "Power Tools",
        "default_points": 150,
        "packaging_type": "Retail Box",
        "image_url": "https://cdn.factoryrewards.local/impact.png",
        "is_active": True,
    }
    resp = await client.post(BASE_URL, json=payload, headers=admin_headers)
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == payload["name"]
    assert data["sku"] == payload["sku"]
    assert data["default_points"] == 150
    assert data["is_active"] is True
    assert "id" in data
    assert "created_at" in data
    assert "updated_at" in data


@pytest.mark.asyncio
async def test_admin_create_product_duplicate_sku(
    client: AsyncClient, admin_headers: dict[str, str], sample_product: Product
):
    """Attempting to create a product with an existing SKU returns HTTP 409 Conflict."""
    payload = {
        "name": "Different Tool Name",
        "sku": sample_product.sku,  # Existing SKU
        "description": "Another description",
        "category": "Tools",
        "default_points": 75,
        "packaging_type": "Box",
    }
    resp = await client.post(BASE_URL, json=payload, headers=admin_headers)
    assert resp.status_code == 409
    assert "already exists" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_admin_create_product_empty_name(client: AsyncClient, admin_headers: dict[str, str]):
    """Product name cannot be empty or whitespace only (HTTP 422)."""
    payload = {
        "name": "   ",
        "sku": "SKU-TEST-EMPTY",
        "default_points": 50,
    }
    resp = await client.post(BASE_URL, json=payload, headers=admin_headers)
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_admin_create_product_negative_points(client: AsyncClient, admin_headers: dict[str, str]):
    """Product points cannot be negative (HTTP 422)."""
    payload = {
        "name": "Negative Point Tool",
        "sku": "SKU-NEG-PTS",
        "default_points": -20,
    }
    resp = await client.post(BASE_URL, json=payload, headers=admin_headers)
    assert resp.status_code == 422


# ---------------------------------------------------------------------------
# Product Retrieval Tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_admin_get_product_success(
    client: AsyncClient, admin_headers: dict[str, str], sample_product: Product
):
    """Admin can retrieve product details by UUID."""
    resp = await client.get(f"{BASE_URL}/{sample_product.id}", headers=admin_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["id"] == str(sample_product.id)
    assert data["sku"] == sample_product.sku
    assert data["name"] == sample_product.name


@pytest.mark.asyncio
async def test_admin_get_product_not_found(client: AsyncClient, admin_headers: dict[str, str]):
    """Requesting non-existent product UUID returns HTTP 404 Not Found."""
    fake_id = uuid.uuid4()
    resp = await client.get(f"{BASE_URL}/{fake_id}", headers=admin_headers)
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# Product Listing & Filtering Tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_admin_list_products_pagination_and_search(
    client: AsyncClient, admin_headers: dict[str, str]
):
    """Admin can paginate and search across products."""
    # Create 3 products
    for i in range(1, 4):
        await client.post(
            BASE_URL,
            json={
                "name": f"Pneumatic Nailer Gen-{i}",
                "sku": f"NAIL-PNEU-{i}",
                "category": "Pneumatics",
                "default_points": 80 * i,
                "packaging_type": "Box",
            },
            headers=admin_headers,
        )

    # List with search
    resp = await client.get(f"{BASE_URL}?search=Pneumatic&page=1&page_size=2", headers=admin_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 3
    assert len(data["items"]) == 2
    assert data["page"] == 1
    assert data["pages"] == 2


@pytest.mark.asyncio
async def test_admin_list_products_filter_active(
    client: AsyncClient,
    admin_headers: dict[str, str],
    sample_product: Product,
    inactive_product: Product,
):
    """Admin can filter product catalog by active status."""
    resp_active = await client.get(f"{BASE_URL}?is_active=true", headers=admin_headers)
    assert resp_active.status_code == 200
    active_skus = [p["sku"] for p in resp_active.json()["items"]]
    assert sample_product.sku in active_skus
    assert inactive_product.sku not in active_skus

    resp_inactive = await client.get(f"{BASE_URL}?is_active=false", headers=admin_headers)
    assert resp_inactive.status_code == 200
    inactive_skus = [p["sku"] for p in resp_inactive.json()["items"]]
    assert inactive_product.sku in inactive_skus
    assert sample_product.sku not in inactive_skus


# ---------------------------------------------------------------------------
# Product Update & Status Tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_admin_update_product_success(
    client: AsyncClient, admin_headers: dict[str, str], sample_product: Product
):
    """Admin can update product details."""
    payload = {
        "name": "Updated Angle Grinder Pro 900W",
        "default_points": 140,
        "description": "Now upgraded with electronic soft start",
    }
    resp = await client.put(f"{BASE_URL}/{sample_product.id}", json=payload, headers=admin_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["name"] == "Updated Angle Grinder Pro 900W"
    assert data["default_points"] == 140
    assert data["description"] == "Now upgraded with electronic soft start"
    assert data["sku"] == sample_product.sku  # Untouched


@pytest.mark.asyncio
async def test_admin_update_product_duplicate_sku(
    client: AsyncClient,
    admin_headers: dict[str, str],
    sample_product: Product,
    inactive_product: Product,
):
    """Attempting to change a product's SKU to an existing one returns HTTP 409 Conflict."""
    payload = {"sku": inactive_product.sku}
    resp = await client.put(f"{BASE_URL}/{sample_product.id}", json=payload, headers=admin_headers)
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_admin_update_product_status(
    client: AsyncClient, admin_headers: dict[str, str], sample_product: Product
):
    """Admin can activate or deactivate a product via status PATCH."""
    # Deactivate
    resp = await client.patch(
        f"{BASE_URL}/{sample_product.id}/status",
        json={"is_active": False},
        headers=admin_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["is_active"] is False

    # Reactivate
    resp2 = await client.patch(
        f"{BASE_URL}/{sample_product.id}/status",
        json={"is_active": True},
        headers=admin_headers,
    )
    assert resp2.status_code == 200
    assert resp2.json()["is_active"] is True


# ---------------------------------------------------------------------------
# RBAC Tests: Customer & Unauthenticated Denial
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_customer_denied_access_to_products(
    client: AsyncClient, customer_headers: dict[str, str], sample_product: Product
):
    """Customer accounts receive HTTP 403 Forbidden on product admin routes."""
    # POST
    resp_create = await client.post(
        BASE_URL,
        json={"name": "Forbidden", "sku": "FORBID-01", "default_points": 10},
        headers=customer_headers,
    )
    assert resp_create.status_code == 403

    # GET
    resp_list = await client.get(BASE_URL, headers=customer_headers)
    assert resp_list.status_code == 403

    # PUT
    resp_update = await client.put(
        f"{BASE_URL}/{sample_product.id}",
        json={"name": "Hacked"},
        headers=customer_headers,
    )
    assert resp_update.status_code == 403


@pytest.mark.asyncio
async def test_unauthenticated_denied_access_to_products(client: AsyncClient):
    """Unauthenticated requests receive HTTP 401 Unauthorized."""
    resp = await client.get(BASE_URL)
    assert resp.status_code == 401
