"""add hashed_password to users

Revision ID: da4dc53cf260
Revises: 652bc9b67ae6
Create Date: 2026-08-18 14:44:28.234471

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'da4dc53cf260'
down_revision: Union[str, None] = '652bc9b67ae6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Note: autogenerate also proposed dropping/recreating the HNSW index on
    # document_chunks.embedding — that's a false positive (the index isn't
    # expressible in the ORM model, only in the earlier migration), so it's
    # intentionally left out here.
    op.add_column('users', sa.Column('hashed_password', sa.String(length=255), nullable=False))


def downgrade() -> None:
    op.drop_column('users', 'hashed_password')
