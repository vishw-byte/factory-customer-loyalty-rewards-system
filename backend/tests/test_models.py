"""Comprehensive tests for all 10 SQLAlchemy declarative models, constraints, and relationships."""

from datetime import date, datetime, timezone
import uuid
import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import Base
from app.models import (
    AuditLog,
    Batch,
    BatchStatus,
    CodeStatus,
    FraudLog,
    FraudReason,
    FraudSeverity,
    Product,
    ProductCode,
    Redemption,
    RedemptionStatus,
    Reward,
    RewardType,
    TransactionType,
    ReferenceType,
    User,
    UserRole,
    UserStatus,
    Wallet,
    WalletTransaction,
)


EXPECTED_TABLES = {
    "users",
    "products",
    "batches",
    "product_codes",
    "wallets",
    "wallet_transactions",
    "rewards",
    "redemptions",
    "fraud_logs",
    "audit_logs",
}


def test_all_10_tables_registered_in_metadata():
    """Verify that all 10 documented models are registered in Base.metadata."""
    registered_tables = set(Base.metadata.tables.keys())
    assert EXPECTED_TABLES.issubset(registered_tables), (
        f"Missing tables in metadata: {EXPECTED_TABLES - registered_tables}"
    )


@pytest.mark.asyncio
async def test_user_model_crud_and_uniqueness(db_session: AsyncSession):
    """Test User creation, role, status, and email uniqueness constraint."""
    user = User(
        email="customer1@example.com",
        password_hash="argon2_hashed_secret_value",
        full_name="Alice Customer",
        phone="+1234567890",
        role=UserRole.CUSTOMER,
        status=UserStatus.ACTIVE,
    )
    db_session.add(user)
    await db_session.flush()

    assert user.id is not None
    assert user.role == UserRole.CUSTOMER
    assert user.status == UserStatus.ACTIVE
    assert user.email == "customer1@example.com"

    # Test unique email constraint
    duplicate_user = User(
        email="customer1@example.com",
        password_hash="another_hash",
        full_name="Duplicate Alice",
        role=UserRole.CUSTOMER,
        status=UserStatus.ACTIVE,
    )
    db_session.add(duplicate_user)
    with pytest.raises(IntegrityError):
        await db_session.flush()
    await db_session.rollback()


@pytest.mark.asyncio
async def test_product_model_and_constraints(db_session: AsyncSession):
    """Test Product creation, SKU uniqueness, and non-negative default_points constraint."""
    product = Product(
        sku="SKU-WIDGET-001",
        name="Industrial Steel Widget",
        description="Heavy-duty steel component",
        category="Hardware",
        default_points=50,
        packaging_type="Standard Box",
        is_active=True,
    )
    db_session.add(product)
    await db_session.flush()

    assert product.id is not None
    assert product.sku == "SKU-WIDGET-001"
    assert product.default_points == 50

    # Duplicate SKU constraint
    dup_product = Product(
        sku="SKU-WIDGET-001",
        name="Duplicate Widget",
        category="Hardware",
        default_points=25,
        packaging_type="Standard Box",
    )
    db_session.add(dup_product)
    with pytest.raises(IntegrityError):
        await db_session.flush()
    await db_session.rollback()

    # Check constraint: negative default_points
    neg_product = Product(
        sku="SKU-NEG-001",
        name="Negative Points Product",
        category="Hardware",
        default_points=-10,
        packaging_type="Standard Box",
    )
    db_session.add(neg_product)
    with pytest.raises(IntegrityError):
        await db_session.flush()
    await db_session.rollback()


@pytest.mark.asyncio
async def test_batch_and_product_code_models(db_session: AsyncSession):
    """Test Batch and ProductCode models, foreign keys, and unique code constraints."""
    product = Product(
        sku="SKU-BATCH-001",
        name="Batch Product",
        category="Components",
        default_points=100,
        packaging_type="Industrial Carton",
    )
    db_session.add(product)
    await db_session.flush()

    # Create Batch
    batch = Batch(
        batch_number="BATCH-2026-0001",
        product_id=product.id,
        quantity=500,
        generated_count=0,
        claimed_count=0,
        status=BatchStatus.PENDING_GENERATION,
        manufacturing_date=date(2026, 1, 15),
        expiry_date=date(2028, 1, 15),
    )
    db_session.add(batch)
    await db_session.flush()

    assert batch.id is not None
    assert batch.batch_number == "BATCH-2026-0001"
    assert batch.status == BatchStatus.PENDING_GENERATION

    # Create ProductCode
    code = ProductCode(
        batch_id=batch.id,
        serial_number="SN-20260115-000001",
        code_hash="sha256_hmac_hash_representation_64chars_abcdef1234567890abcdef123456",
        status=CodeStatus.ACTIVE,
    )
    db_session.add(code)
    await db_session.flush()

    assert code.id is not None
    assert code.status == CodeStatus.ACTIVE

    # Test unique code_hash constraint
    dup_code = ProductCode(
        batch_id=batch.id,
        serial_number="SN-20260115-000002",
        code_hash="sha256_hmac_hash_representation_64chars_abcdef1234567890abcdef123456",
        status=CodeStatus.ACTIVE,
    )
    db_session.add(dup_code)
    with pytest.raises(IntegrityError):
        await db_session.flush()
    await db_session.rollback()


@pytest.mark.asyncio
async def test_wallet_and_transaction_ledger(db_session: AsyncSession):
    """Test Wallet, immutable transaction ledger, and non-negative balance constraint."""
    user = User(
        email="wallet_user@example.com",
        password_hash="wallet_user_hash",
        full_name="Wallet Test User",
        role=UserRole.CUSTOMER,
        status=UserStatus.ACTIVE,
    )
    db_session.add(user)
    await db_session.flush()

    # Create Wallet
    wallet = Wallet(
        customer_id=user.id,
        balance=0,
        lifetime_earned=0,
        lifetime_redeemed=0,
    )
    db_session.add(wallet)
    await db_session.flush()

    assert wallet.id is not None
    assert wallet.balance == 0

    # Add credit transaction to ledger
    tx1 = WalletTransaction(
        wallet_id=wallet.id,
        amount=100,
        transaction_type=TransactionType.CREDIT,
        reference_type=ReferenceType.PRODUCT_CODE,
        reference_id=uuid.uuid4(),
        balance_after=100,
        notes="Points claimed from product scan",
    )
    wallet.balance = 100
    wallet.lifetime_earned = 100
    db_session.add(tx1)
    await db_session.flush()

    assert tx1.id is not None
    assert tx1.balance_after == 100

    # Negative balance check constraint test
    wallet.balance = -50
    with pytest.raises(IntegrityError):
        await db_session.flush()
    await db_session.rollback()


@pytest.mark.asyncio
async def test_reward_and_redemption_models(db_session: AsyncSession):
    """Test Reward stock check constraints and Redemption lifecycle record."""
    # Create User and Reward
    user = User(
        email="reward_user@example.com",
        password_hash="reward_user_hash",
        full_name="Reward Tester",
        role=UserRole.CUSTOMER,
        status=UserStatus.ACTIVE,
    )
    reward = Reward(
        title="10% Discount Voucher",
        description="Factory discount voucher",
        category="Discounts",
        point_cost=250,
        stock_quantity=50,
        reward_type=RewardType.DIGITAL_VOUCHER,
        is_active=True,
    )
    db_session.add_all([user, reward])
    await db_session.flush()

    assert reward.id is not None
    assert reward.stock_quantity == 50

    # Create Redemption record
    redemption = Redemption(
        customer_id=user.id,
        reward_id=reward.id,
        points_spent=250,
        status=RedemptionStatus.PENDING,
        shipping_address="123 Industrial Way, Factory City, FC 12345",
    )
    db_session.add(redemption)
    await db_session.flush()

    assert redemption.id is not None
    assert redemption.status == RedemptionStatus.PENDING

    # Reward stock_quantity >= 0 check constraint
    neg_reward = Reward(
        title="Invalid Reward",
        category="Merchandise",
        reward_type=RewardType.PHYSICAL_GOOD,
        point_cost=100,
        stock_quantity=-5,
    )
    db_session.add(neg_reward)
    with pytest.raises(IntegrityError):
        await db_session.flush()
    await db_session.rollback()


@pytest.mark.asyncio
async def test_fraud_log_and_audit_log_models(db_session: AsyncSession):
    """Test FraudLog and AuditLog model fields and enums."""
    user = User(
        email="fraud_audit@example.com",
        password_hash="hash_pass",
        full_name="Audit Subject",
        role=UserRole.CUSTOMER,
        status=UserStatus.ACTIVE,
    )
    admin = User(
        email="admin_audit@example.com",
        password_hash="admin_hash_pass",
        full_name="Admin Auditor",
        role=UserRole.ADMIN,
        status=UserStatus.ACTIVE,
    )
    db_session.add_all([user, admin])
    await db_session.flush()

    # Fraud log
    fraud_log = FraudLog(
        customer_id=user.id,
        attempted_code_hash="fake_hash_1234567890abcdef1234567890abcdef1234567890abcdef12345678",
        ip_address="192.168.1.100",
        user_agent="Mozilla/5.0 TestScanner",
        failure_reason=FraudReason.RATE_LIMIT,
        severity=FraudSeverity.HIGH,
    )
    db_session.add(fraud_log)

    # Audit log
    audit_log = AuditLog(
        admin_id=admin.id,
        action="BATCH_CREATED",
        target_entity="batch",
        target_id=uuid.uuid4(),
        change_diff='{"quantity": 1000, "status": "ACTIVE"}',
        ip_address="192.168.1.10",
    )
    db_session.add(audit_log)
    await db_session.flush()

    assert fraud_log.id is not None
    assert fraud_log.failure_reason == FraudReason.RATE_LIMIT
    assert fraud_log.severity == FraudSeverity.HIGH

    assert audit_log.id is not None
    assert audit_log.action == "BATCH_CREATED"
