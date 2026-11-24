import uuid
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_root_health(async_client: AsyncClient):
    """Test the root /health endpoint."""
    response = await async_client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "app" in data
    # Observability middleware headers
    assert "x-request-id" in response.headers
    assert "x-process-time" in response.headers
    uuid.UUID(response.headers["x-request-id"])  # Valid UUID


@pytest.mark.asyncio
async def test_api_v1_health(async_client: AsyncClient):
    """Test the /api/v1/health endpoint."""
    response = await async_client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["version"] == "1.0.0"
    assert "timestamp" in data
    assert "environment" in data
    assert "x-request-id" in response.headers


@pytest.mark.asyncio
async def test_api_v1_readiness(async_client: AsyncClient):
    """Test the /api/v1/ready database readiness probe."""
    response = await async_client.get("/api/v1/ready")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ready"
    assert data["database"] == "connected"
    assert "timestamp" in data
