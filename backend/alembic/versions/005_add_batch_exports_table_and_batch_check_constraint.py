"""Add batch_exports table and batch quantity check constraint.

Revision ID: 005_add_batch_exports_and_check_constraint
Revises: 004_add_revoked_at_to_product_codes
Create Date: 2026-11-21 23:40:00

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = '005_add_batch_exports_and_check_constraint'
down_revision: Union[str, None] = '004_add_revoked_at_to_product_codes'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create batch_exports table
    op.create_table(
        'batch_exports',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('batch_id', sa.Uuid(), nullable=False),
        sa.Column('created_by_id', sa.Uuid(), nullable=False),
        sa.Column('encrypted_payload', sa.LargeBinary(), nullable=False),
        sa.Column('nonce', sa.LargeBinary(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('download_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('max_downloads', sa.Integer(), nullable=False, server_default='3'),
        sa.Column('last_downloaded_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_downloaded_by_id', sa.Uuid(), nullable=True),
        sa.Column('is_finalized', sa.Boolean(), nullable=False, server_default='false'),
        sa.ForeignKeyConstraint(['batch_id'], ['batches.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['created_by_id'], ['users.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['last_downloaded_by_id'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_batch_exports_batch_id', 'batch_exports', ['batch_id'], unique=True)
    op.create_index('ix_batch_exports_created_by_id', 'batch_exports', ['created_by_id'], unique=False)
    op.create_index('ix_batch_exports_last_downloaded_by_id', 'batch_exports', ['last_downloaded_by_id'], unique=False)

    # 2. Add check constraint to batches (PostgreSQL syntax)
    op.create_check_constraint(
        'check_batch_generated_count_le_quantity',
        'batches',
        'generated_count <= quantity',
    )


def downgrade() -> None:
    op.drop_constraint('check_batch_generated_count_le_quantity', 'batches', type_='check')
    op.drop_index('ix_batch_exports_last_downloaded_by_id', table_name='batch_exports')
    op.drop_index('ix_batch_exports_created_by_id', table_name='batch_exports')
    op.drop_index('ix_batch_exports_batch_id', table_name='batch_exports')
    op.drop_table('batch_exports')
