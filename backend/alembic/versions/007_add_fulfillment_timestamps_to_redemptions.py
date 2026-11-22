"""Add fulfillment timestamps to redemptions.

Revision ID: 007_add_fulfillment_timestamps_to_redemptions
Revises: 006_rewards_and_redemptions_phase7
Create Date: 2026-11-22 14:35:00

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = '007_add_fulfillment_timestamps_to_redemptions'
down_revision: Union[str, None] = '006_rewards_and_redemptions_phase7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('redemptions', sa.Column('shipped_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('redemptions', sa.Column('delivered_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('redemptions', sa.Column('cancelled_at', sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column('redemptions', 'cancelled_at')
    op.drop_column('redemptions', 'delivered_at')
    op.drop_column('redemptions', 'shipped_at')
