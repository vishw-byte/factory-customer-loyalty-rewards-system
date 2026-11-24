"""
Phase 11: Comprehensive End-to-End Factory Lifecycle Integration Test.
Executes the full 17-step factory manufacturing, customer claiming, wallet ledger,
reward redemption, shipment, delivery, and atomic refund lifecycle.
"""

from datetime import date, timedelta
import uuid
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.core.rate_limit import reset_rate_limit_state
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.reward import Reward, RewardStatus, RewardType
from app.models.user import User, UserRole
from app.models.wallet import ReferenceType, TransactionType, Wallet, WalletTransaction
from app.services.auth_service import create_admin_user

TEST_DB_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(
    TEST_DB_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


@pytest.fixture(autouse=True)
def reset_state():
    reset_rate_limit_state()
    yield
    reset_rate_limit_state()


@pytest.fixture
async def db_session():
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with TestSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def client(db_session: AsyncSession):
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_complete_factory_lifecycle_e2e(client: AsyncClient, db_session: AsyncSession):
    """
    Complete 17-step end-to-end integration scenario:
    1. Admin logs in.
    2. Admin creates a product.
    3. Admin creates a manufacturing batch.
    4. Admin generates unique product codes.
    5. Admin exports the secure packaging manifest.
    6. Customer registers and logs in.
    7. Customer claims the generated code.
    8. Customer receives loyalty points.
    9. Wallet balance and ledger transaction are verified.
    10. Customer views rewards catalog.
    11. Customer redeems a physical reward.
    12. Admin sees the pending redemption.
    13. Admin ships the order with tracking information.
    14. Admin marks the order delivered.
    15. Verify wallet balance and redemption history.
    16. Test rejection and refund using a separate pending redemption.
    17. Verify that the same redemption cannot receive duplicate refunds.
    """

    # -------------------------------------------------------------------------
    # STEP 1: Admin logs in
    # -------------------------------------------------------------------------
    admin_user = await create_admin_user(
        db=db_session,
        email="factory.admin@enterprise.com",
        password="AdminSecurePassword2026!",
        full_name="Plant Operations Lead",
    )
    await db_session.commit()

    login_resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "factory.admin@enterprise.com", "password": "AdminSecurePassword2026!"},
    )
    assert login_resp.status_code == 200
    admin_token = login_resp.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # -------------------------------------------------------------------------
    # STEP 2: Admin creates a product
    # -------------------------------------------------------------------------
    prod_payload = {
        "name": "Industrial Impact Driver Pro",
        "sku": "SKU-IMP-2026-X1",
        "description": "High torque cordless factory impact driver",
        "category": "Power Tools",
        "default_points": 250,
        "packaging_type": "BOX",
        "is_active": True,
    }
    prod_resp = await client.post("/api/v1/admin/products", json=prod_payload, headers=admin_headers)
    assert prod_resp.status_code == 201
    product_data = prod_resp.json()
    product_id = product_data["id"]
    assert product_data["sku"] == "SKU-IMP-2026-X1"
    assert product_data["default_points"] == 250

    # -------------------------------------------------------------------------
    # STEP 3: Admin creates a manufacturing batch
    # -------------------------------------------------------------------------
    batch_payload = {
        "product_id": product_id,
        "batch_number": "BATCH-2026-RUN-01",
        "quantity": 10,
        "manufacturing_date": str(date.today() - timedelta(days=1)),
        "expiry_date": str(date.today() + timedelta(days=365)),
        "points_override": 300,  # 300 points per code for this special batch
    }
    batch_resp = await client.post("/api/v1/admin/batches", json=batch_payload, headers=admin_headers)
    assert batch_resp.status_code == 201
    batch_data = batch_resp.json()
    batch_id = batch_data["id"]
    assert batch_data["quantity"] == 10
    assert batch_data["points_override"] == 300

    # -------------------------------------------------------------------------
    # STEP 4: Admin generates unique product codes
    # -------------------------------------------------------------------------
    gen_resp = await client.post(
        f"/api/v1/admin/batches/{batch_id}/generate-codes",
        json={"quantity": 2, "reference": "Run #01 packaging run"},
        headers=admin_headers,
    )
    assert gen_resp.status_code == 201
    gen_data = gen_resp.json()
    assert gen_data["codes_generated"] == 2

    # -------------------------------------------------------------------------
    # STEP 5: Admin exports the secure packaging manifest
    # -------------------------------------------------------------------------
    # Check export status first
    status_resp = await client.get(
        f"/api/v1/admin/batches/{batch_id}/codes/export/status", headers=admin_headers
    )
    assert status_resp.status_code == 200
    assert status_resp.json()["is_available"] is True

    # Download manifest CSV containing plain codes for commercial printing
    manifest_resp = await client.get(
        f"/api/v1/admin/batches/{batch_id}/codes/export", headers=admin_headers
    )
    assert manifest_resp.status_code == 200
    manifest_csv = manifest_resp.text
    lines = [line.strip() for line in manifest_csv.strip().splitlines() if line.strip()]
    # Header: serial_number,product_code,qr_payload
    assert len(lines) >= 3  # Header + 2 generated codes
    code_1 = lines[1].split(",")[1].strip()
    code_2 = lines[2].split(",")[1].strip()

    # Finalize/burn the manifest stream
    finalize_resp = await client.post(
        f"/api/v1/admin/batches/{batch_id}/codes/export/finalize", headers=admin_headers
    )
    assert finalize_resp.status_code == 200
    assert finalize_resp.json()["is_finalized"] is True

    # -------------------------------------------------------------------------
    # STEP 6: Customer registers and logs in
    # -------------------------------------------------------------------------
    cust_reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "loyal.customer@factory.com",
            "password": "CustomerSecurePass123!",
            "full_name": "Loyal Tester",
        },
    )
    assert cust_reg.status_code == 201

    cust_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "loyal.customer@factory.com", "password": "CustomerSecurePass123!"},
    )
    assert cust_login.status_code == 200
    customer_token = cust_login.json()["access_token"]
    customer_headers = {"Authorization": f"Bearer {customer_token}"}

    # -------------------------------------------------------------------------
    # STEP 7: Customer claims code #1
    # -------------------------------------------------------------------------
    claim_resp = await client.post(
        "/api/v1/customer/codes/claim",
        json={"product_code": code_1},
        headers=customer_headers,
    )
    assert claim_resp.status_code == 200

    # -------------------------------------------------------------------------
    # STEP 8 & 9: Verify loyalty points credit, wallet balance, and ledger
    # -------------------------------------------------------------------------
    claim_data = claim_resp.json()
    assert claim_data["points_earned"] == 300  # From batch points_override
    assert claim_data["updated_balance"] == 300

    # Verify wallet endpoint
    wallet_resp = await client.get("/api/v1/customer/wallet", headers=customer_headers)
    assert wallet_resp.status_code == 200
    wallet_data = wallet_resp.json()
    assert wallet_data["balance"] == 300
    assert wallet_data["lifetime_earned"] == 300
    assert wallet_data["lifetime_redeemed"] == 0

    # Verify ledger transactions
    tx_resp = await client.get("/api/v1/customer/wallet/transactions", headers=customer_headers)
    assert tx_resp.status_code == 200
    tx_data = tx_resp.json()
    assert len(tx_data["items"]) == 1
    assert tx_data["items"][0]["amount"] == 300
    assert tx_data["items"][0]["transaction_type"] == "CREDIT"
    assert tx_data["items"][0]["reference_type"] == "PRODUCT_CODE"

    # Also claim code #2 to fund balance to 600 points for multiple redemptions
    claim2_resp = await client.post(
        "/api/v1/customer/codes/claim",
        json={"product_code": code_2},
        headers=customer_headers,
    )
    assert claim2_resp.status_code == 200
    assert claim2_resp.json()["updated_balance"] == 600

    # -------------------------------------------------------------------------
    # STEP 10: Customer views rewards catalog (Admin seeds a physical reward)
    # -------------------------------------------------------------------------
    reward_payload = {
        "name": "Precision Heavy-Duty Bit Set",
        "description": "24-piece hardened titanium drill bit kit",
        "points_required": 200,
        "stock_quantity": 5,
        "status": "ACTIVE",
    }
    reward_resp = await client.post(
        "/api/v1/admin/rewards", json=reward_payload, headers=admin_headers
    )
    assert reward_resp.status_code == 201
    reward_id = reward_resp.json()["id"]

    cust_rewards = await client.get("/api/v1/customer/rewards", headers=customer_headers)
    assert cust_rewards.status_code == 200
    assert len(cust_rewards.json()["items"]) >= 1

    # -------------------------------------------------------------------------
    # STEP 11: Customer redeems a physical reward (Order #1)
    # -------------------------------------------------------------------------
    order1_resp = await client.post(
        f"/api/v1/customer/rewards/{reward_id}/redeem",
        json={"shipping_address": "Factory Assembly Unit 4, Gate 2, Detroit, MI 48201"},
        headers=customer_headers,
    )
    assert order1_resp.status_code == 200
    order1_data = order1_resp.json()
    order1_id = order1_data["redemption_id"]
    assert order1_data["status"] == "PENDING"
    assert order1_data["points_spent"] == 200
    assert order1_data["remaining_balance"] == 400

    # -------------------------------------------------------------------------
    # STEP 12: Admin sees pending redemption
    # -------------------------------------------------------------------------
    admin_orders_resp = await client.get(
        "/api/v1/admin/redemptions?status=PENDING", headers=admin_headers
    )
    assert admin_orders_resp.status_code == 200
    pending_items = admin_orders_resp.json()["items"]
    assert any(item["id"] == order1_id for item in pending_items)

    # -------------------------------------------------------------------------
    # STEP 13: Admin ships order with courier tracking information
    # -------------------------------------------------------------------------
    ship_resp = await client.patch(
        f"/api/v1/admin/redemptions/{order1_id}/status",
        json={"status": "SHIPPED", "tracking_number": "TRK-FEDEX-9876543210"},
        headers=admin_headers,
    )
    assert ship_resp.status_code == 200
    assert ship_resp.json()["status"] == "SHIPPED"
    assert ship_resp.json()["tracking_number"] == "TRK-FEDEX-9876543210"

    # -------------------------------------------------------------------------
    # STEP 14: Admin marks the order delivered
    # -------------------------------------------------------------------------
    deliver_resp = await client.patch(
        f"/api/v1/admin/redemptions/{order1_id}/status",
        json={"status": "DELIVERED"},
        headers=admin_headers,
    )
    assert deliver_resp.status_code == 200
    assert deliver_resp.json()["status"] == "DELIVERED"

    # -------------------------------------------------------------------------
    # STEP 15: Verify wallet balance and redemption history
    # -------------------------------------------------------------------------
    history_resp = await client.get("/api/v1/customer/redemptions", headers=customer_headers)
    assert history_resp.status_code == 200
    hist_items = history_resp.json()["items"]
    assert any(item["id"] == order1_id and item["status"] == "DELIVERED" for item in hist_items)

    # -------------------------------------------------------------------------
    # STEP 16: Test rejection and refund using a separate pending redemption (Order #2)
    # -------------------------------------------------------------------------
    order2_resp = await client.post(
        f"/api/v1/customer/rewards/{reward_id}/redeem",
        json={"shipping_address": "Warehouse 10, Loading Bay C, Chicago, IL 60601"},
        headers=customer_headers,
    )
    assert order2_resp.status_code == 200
    order2_id = order2_resp.json()["redemption_id"]

    # Balance after order 2: 400 - 200 = 200 points
    bal_before_reject = (await client.get("/api/v1/customer/wallet", headers=customer_headers)).json()["balance"]
    assert bal_before_reject == 200

    # Admin rejects order #2 with mandatory rejection reason -> triggers atomic refund
    reject_resp = await client.patch(
        f"/api/v1/admin/redemptions/{order2_id}/status",
        json={"status": "REJECTED", "rejection_reason": "Out of delivery area for physical freight"},
        headers=admin_headers,
    )
    assert reject_resp.status_code == 200
    assert reject_resp.json()["status"] == "REJECTED"
    assert reject_resp.json()["rejection_reason"] == "Out of delivery area for physical freight"

    # Verify points refunded back to customer wallet: 200 + 200 = 400
    bal_after_reject = (await client.get("/api/v1/customer/wallet", headers=customer_headers)).json()["balance"]
    assert bal_after_reject == 400

    # Verify refund transaction in ledger
    tx_list = (await client.get("/api/v1/customer/wallet/transactions", headers=customer_headers)).json()["items"]
    refund_tx = next((t for t in tx_list if t["transaction_type"] == "REFUND"), None)
    assert refund_tx is not None
    assert refund_tx["amount"] == 200
    assert refund_tx["reference_id"] == str(order2_id)

    # -------------------------------------------------------------------------
    # STEP 17: Verify duplicate refund protection (terminal state transition blocked)
    # -------------------------------------------------------------------------
    duplicate_reject_resp = await client.patch(
        f"/api/v1/admin/redemptions/{order2_id}/status",
        json={"status": "REJECTED", "rejection_reason": "Second rejection attempt"},
        headers=admin_headers,
    )
    # Already in terminal REJECTED status, so status transition is rejected with 400
    assert duplicate_reject_resp.status_code == 400
    assert "already in REJECTED status" in duplicate_reject_resp.json()["detail"]

    # Balance remains exactly 400 points (no double refund)
    final_balance = (await client.get("/api/v1/customer/wallet", headers=customer_headers)).json()["balance"]
    assert final_balance == 400
