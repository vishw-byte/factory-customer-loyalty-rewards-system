"""Add image_url to products and make expiry_date nullable on batches.

Revision ID: 003_product_image_and_batch_expiry
Revises: 002_add_refresh_tokens
Create Date: 2026-11-21 22:50:00

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = '003_product_image_and_batch_expiry'
down_revision: Union[str, None] = '002_add_refresh_tokens'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add image_url to products table
    op.add_column(
        'products',
        sa.Column('image_url', sa.String(length=500), nullable=True),
    )
    # Make expiry_date nullable on batches table
    op.alter_column(
        'batches',
        'expiry_date',
        existing_type=sa.Date(),
        nullable=True,
    )


def downgrade() -> None:
    op.alter_column(
        'batches',
        'expiry_date',
        existing_type=sa.Date(),
        nullable=False,
    )
    op.drop_column('products', 'image_url')
