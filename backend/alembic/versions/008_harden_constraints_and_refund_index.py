"""Harden database constraints, add partial unique refund index, and rejection reason.

Revision ID: 008_harden_constraints_and_refund_index
Revises: 007_add_fulfillment_timestamps_to_redemptions
Create Date: 2026-11-22 15:30:00

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = '008_harden_constraints_and_refund_index'
down_revision: Union[str, None] = '007_add_fulfillment_timestamps_to_redemptions'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()

    # --- Pre-Condition Integrity Checks ---
    # 1. Check for duplicate refunds before creating unique index
    dup_refunds = bind.execute(sa.text("""
        SELECT reference_id, COUNT(*) AS cnt
        FROM wallet_transactions
        WHERE reference_type = 'REDEMPTION' AND transaction_type = 'REFUND'
        GROUP BY reference_id
        HAVING COUNT(*) > 1
    """)).fetchall()
    if dup_refunds:
        raise RuntimeError(
            f"Migration 008 aborted: Found duplicate refunds in wallet_transactions: {dup_refunds}. "
            "Resolve duplicates manually before creating the unique index."
        )

    # 2. Check for zero-amount transactions
    zero_amount = bind.execute(sa.text("""
        SELECT COUNT(*) FROM wallet_transactions WHERE amount = 0
    """)).scalar()
    if zero_amount and zero_amount > 0:
        raise RuntimeError(
            f"Migration 008 aborted: Found {zero_amount} transactions with amount == 0 in wallet_transactions."
        )

    # 3. Check for non-positive product default points
    invalid_products = bind.execute(sa.text("""
        SELECT COUNT(*) FROM products WHERE default_points <= 0
    """)).scalar()
    if invalid_products and invalid_products > 0:
        raise RuntimeError(
            f"Migration 008 aborted: Found {invalid_products} products with default_points <= 0."
        )

    # 4. Check for non-positive batch points overrides
    invalid_batches = bind.execute(sa.text("""
        SELECT COUNT(*) FROM batches WHERE points_override IS NOT NULL AND points_override <= 0
    """)).scalar()
    if invalid_batches and invalid_batches > 0:
        raise RuntimeError(
            f"Migration 008 aborted: Found {invalid_batches} batches with points_override <= 0."
        )

    # --- Schema Upgrades ---
    # 1. Add rejection_reason column to redemptions
    op.add_column('redemptions', sa.Column('rejection_reason', sa.Text(), nullable=True))

    # 2. Add partial unique index on wallet_transactions
    op.create_index(
        'uq_single_refund_per_redemption',
        'wallet_transactions',
        ['reference_id'],
        unique=True,
        postgresql_where=sa.text("reference_type = 'REDEMPTION' AND transaction_type = 'REFUND'"),
        sqlite_where=sa.text("reference_type = 'REDEMPTION' AND transaction_type = 'REFUND'"),
    )

    # 3. Add check_transaction_amount_nonzero to wallet_transactions
    op.create_check_constraint(
        'check_transaction_amount_nonzero',
        'wallet_transactions',
        'amount != 0',
    )

    # 4. Replace check_product_points_non_negative with check_product_points_positive on products
    try:
        op.drop_constraint('check_product_points_non_negative', 'products', type_='check')
    except Exception:
        pass
    op.create_check_constraint(
        'check_product_points_positive',
        'products',
        'default_points > 0',
    )

    # 5. Add check_batch_points_override_positive on batches
    op.create_check_constraint(
        'check_batch_points_override_positive',
        'batches',
        'points_override IS NULL OR points_override > 0',
    )


def downgrade() -> None:
    # 5. Revert batch check constraint
    op.drop_constraint('check_batch_points_override_positive', 'batches', type_='check')

    # 4. Revert product check constraint
    op.drop_constraint('check_product_points_positive', 'products', type_='check')
    op.create_check_constraint(
        'check_product_points_non_negative',
        'products',
        'default_points >= 0',
    )

    # 3. Revert wallet_transactions amount constraint
    op.drop_constraint('check_transaction_amount_nonzero', 'wallet_transactions', type_='check')

    # 2. Revert partial unique index
    op.drop_index('uq_single_refund_per_redemption', table_name='wallet_transactions')

    # 1. Revert rejection_reason column
    op.drop_column('redemptions', 'rejection_reason')
