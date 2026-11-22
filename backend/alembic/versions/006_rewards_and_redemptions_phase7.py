"""Update rewards and redemptions tables for Phase 7.

Revision ID: 006_rewards_and_redemptions_phase7
Revises: 005_add_batch_exports_and_check_constraint
Create Date: 2026-11-22 13:10:00

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = '006_rewards_and_redemptions_phase7'
down_revision: Union[str, None] = '005_add_batch_exports_and_check_constraint'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Update rewards table
    op.alter_column('rewards', 'title', new_column_name='name')
    op.alter_column('rewards', 'point_cost', new_column_name='points_required')
    op.add_column('rewards', sa.Column('redeemed_count', sa.Integer(), nullable=False, server_default='0'))
    op.add_column('rewards', sa.Column('status', sa.String(length=20), nullable=False, server_default='ACTIVE'))
    op.create_index(op.f('ix_rewards_status'), 'rewards', ['status'], unique=False)
    op.create_index(op.f('ix_rewards_name'), 'rewards', ['name'], unique=False)
    op.create_check_constraint('check_reward_points_required_positive', 'rewards', 'points_required > 0')
    op.create_check_constraint('check_reward_redeemed_count_non_negative', 'rewards', 'redeemed_count >= 0')

    # 2. Update redemptions table
    op.alter_column('redemptions', 'shipping_address', existing_type=sa.Text(), nullable=True)
    op.add_column('redemptions', sa.Column('idempotency_key', sa.String(length=255), nullable=True))
    op.create_index(op.f('ix_redemptions_idempotency_key'), 'redemptions', ['idempotency_key'], unique=False)
    op.create_unique_constraint('uq_redemption_customer_idempotency', 'redemptions', ['customer_id', 'idempotency_key'])


def downgrade() -> None:
    # 2. Revert redemptions table
    op.drop_constraint('uq_redemption_customer_idempotency', 'redemptions', type_='unique')
    op.drop_index(op.f('ix_redemptions_idempotency_key'), table_name='redemptions')
    op.drop_column('redemptions', 'idempotency_key')
    op.alter_column('redemptions', 'shipping_address', existing_type=sa.Text(), nullable=False)

    # 1. Revert rewards table
    op.drop_constraint('check_reward_redeemed_count_non_negative', 'rewards', type_='check')
    op.drop_constraint('check_reward_points_required_positive', 'rewards', type_='check')
    op.drop_index(op.f('ix_rewards_name'), table_name='rewards')
    op.drop_index(op.f('ix_rewards_status'), table_name='rewards')
    op.drop_column('rewards', 'status')
    op.drop_column('rewards', 'redeemed_count')
    op.alter_column('rewards', 'points_required', new_column_name='point_cost')
    op.alter_column('rewards', 'name', new_column_name='title')
