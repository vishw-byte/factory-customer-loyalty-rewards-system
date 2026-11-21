"""Add revoked_at column to product_codes table.

Revision ID: 004_add_revoked_at_to_product_codes
Revises: 003_product_image_and_batch_expiry
Create Date: 2026-11-21 23:15:00

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = '004_add_revoked_at_to_product_codes'
down_revision: Union[str, None] = '003_product_image_and_batch_expiry'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'product_codes',
        sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index('ix_product_codes_revoked_at', 'product_codes', ['revoked_at'], unique=False)


def downgrade() -> None:
    op.drop_index('ix_product_codes_revoked_at', table_name='product_codes')
    op.drop_column('product_codes', 'revoked_at')
